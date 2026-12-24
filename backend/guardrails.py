import re
from typing import Tuple, List, Optional
import sqlglot
from sqlglot import exp
from backend.config import settings

class GuardrailViolation(Exception):
    """Raised when a generated query violates security policies."""
    def __init__(self, message: str, code: str = "POLICY_VIOLATION"):
        super().__init__(message)
        self.message = message
        self.code = code


# Disallowed AST expressions anywhere in the query tree
DISALLOWED_AST_NODES = (
    exp.Drop,
    exp.Delete,
    exp.Update,
    exp.Insert,
    exp.Alter,
    exp.Create,
    exp.TruncateTable,
    exp.Command,
    exp.Transaction,
    exp.Commit,
    exp.Rollback,
    exp.Set,
    exp.Merge,
    exp.Pragma,
    exp.Grant,
    exp.Revoke,
)

# Dangerous functions that could cause denial of service, file system access or privilege abuse
DANGEROUS_FUNCTIONS = {
    "pg_sleep",
    "pg_terminate_backend",
    "pg_cancel_backend",
    "pg_read_file",
    "pg_read_binary_file",
    "pg_write_file",
    "lo_import",
    "lo_export",
    "query_to_xml",
    "system",
    "load_extension",
}

# Dangerous system tables that should not be queried
SENSITIVE_TABLES = {
    "pg_shadow",
    "pg_authid",
    "pg_user",
    "sqlite_master",
}

# Mutation keywords to detect even if parser is tricked
MUTATION_KEYWORDS = {"DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE", "GRANT", "REVOKE", "MERGE"}


class SQLGuardrail:
    """
    Parses and enforces AST safety checks using sqlglot:
    1. Blocks multiple statements
    2. Blocks DROP, DELETE, UPDATE, INSERT, ALTER, TRUNCATE, CREATE, etc.
    3. Blocks dangerous function calls (e.g. pg_sleep, system calls)
    4. Blocks access to sensitive system tables
    5. Enforces row LIMIT clamp (adds limit or clamps existing limit <= MAX_ROW_LIMIT)
    """

    def __init__(self, max_row_limit: int = settings.MAX_ROW_LIMIT, dialect: Optional[str] = None):
        self.max_row_limit = max_row_limit
        if dialect:
            self.dialect = dialect
        else:
            self.dialect = "postgres" if settings.DATABASE_URL.startswith("postgres") else "sqlite"

    def clean_query_string(self, raw_query: str) -> str:
        """Strips surrounding markdown blocks, backticks, and extra whitespace."""
        query = raw_query.strip()
        if query.startswith("```sql"):
            query = query[6:]
        elif query.startswith("```"):
            query = query[3:]
        if query.endswith("```"):
            query = query[:-3]
        return query.strip()

    def validate_and_transform(self, raw_sql: str) -> Tuple[str, dict]:
        """
        Main entry point for guardrail enforcement.
        Returns:
            (sanitized_executable_sql, audit_dict)
        Raises:
            GuardrailViolation if query is forbidden or unsafe.
        """
        sql = self.clean_query_string(raw_sql)
        if not sql:
            raise GuardrailViolation("Empty SQL query provided.", code="EMPTY_QUERY")

        # 1. Multi-statement check via regex inspection
        # Remove string literals and comments to analyze statement separators reliably
        cleaned_no_quotes = re.sub(r"'(?:''|[^'])*'", "''", sql)
        cleaned_no_quotes = re.sub(r"--.*$", "", cleaned_no_quotes, flags=re.MULTILINE)
        cleaned_no_quotes = re.sub(r"/\*.*?\*/", "", cleaned_no_quotes, flags=re.DOTALL)

        semicolon_count = cleaned_no_quotes.count(";")
        if semicolon_count > 1:
            raise GuardrailViolation(
                "Multiple statements detected. Only a single SELECT query is allowed.",
                code="MULTIPLE_STATEMENTS"
            )
        elif semicolon_count == 1:
            after_semicolon = cleaned_no_quotes.split(";", 1)[1].strip()
            if after_semicolon:
                raise GuardrailViolation(
                    "Multiple statements detected after semicolon.",
                    code="MULTIPLE_STATEMENTS"
                )

        # 2. Parse using sqlglot
        try:
            expressions = sqlglot.parse(sql, read=self.dialect)
        except Exception as e:
            try:
                expressions = sqlglot.parse(sql)
            except Exception as inner_e:
                # If cannot parse at all, check if it has mutation keywords
                tokens = set(re.findall(r"\b[A-Za-z_]+\b", sql.upper()))
                found_mut = tokens.intersection(MUTATION_KEYWORDS)
                if found_mut:
                    raise GuardrailViolation(
                        f"Forbidden operation '{list(found_mut)[0]}' detected in unparseable statement.",
                        code="FORBIDDEN_OPERATION"
                    )
                raise GuardrailViolation(f"SQL Syntax parsing error: {str(e)}", code="PARSE_ERROR")

        if not expressions:
            raise GuardrailViolation("No valid SQL expression parsed.", code="EMPTY_PARSE")

        if len(expressions) > 1:
            raise GuardrailViolation(
                f"Multiple statements detected ({len(expressions)} parsed). Only a single SELECT statement is allowed.",
                code="MULTIPLE_STATEMENTS"
            )

        expr = expressions[0]

        # 3. Disallowed statement types anywhere in the AST
        for node in expr.walk():
            if isinstance(node, DISALLOWED_AST_NODES):
                op_name = node.key.upper() if hasattr(node, "key") else type(node).__name__.upper()
                raise GuardrailViolation(
                    f"Forbidden operation '{op_name}' detected. Only read-only SELECT queries are permitted.",
                    code="FORBIDDEN_OPERATION"
                )

            # Check function calls
            if isinstance(node, (exp.Anonymous, exp.Func)):
                func_name = node.name.lower() if hasattr(node, "name") else ""
                if func_name in DANGEROUS_FUNCTIONS:
                    raise GuardrailViolation(
                        f"Forbidden function call '{func_name}' detected.",
                        code="DANGEROUS_FUNCTION"
                    )

            # Check table access
            if isinstance(node, exp.Table):
                table_name = node.name.lower() if hasattr(node, "name") else ""
                if table_name in SENSITIVE_TABLES:
                    raise GuardrailViolation(
                        f"Forbidden access to sensitive system table '{table_name}'.",
                        code="SENSITIVE_TABLE"
                    )

        # 4. Check root query type: must be Select or set operations (Union, Intersect, Except) or CTE (With)
        is_select_root = False
        target_select = expr
        if isinstance(expr, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
            is_select_root = True
            target_select = expr
        elif isinstance(expr, exp.With):
            if isinstance(expr.this, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
                is_select_root = True
                target_select = expr.this

        if not is_select_root:
            raise GuardrailViolation(
                f"Statement must be a SELECT query, received: {type(expr).__name__}",
                code="NON_SELECT_ROOT"
            )

        # 5. Enforce LIMIT clamp on the primary select query
        limit_applied = self.max_row_limit
        existing_limit = target_select.args.get("limit")

        if existing_limit is None:
            # Query has no limit -> add limit
            target_select = target_select.limit(self.max_row_limit)
            if expr is not target_select:
                expr.set("this", target_select)
            else:
                expr = target_select
        else:
            # Query already has a limit -> clamp it if it exceeds max_row_limit
            try:
                limit_val_expr = existing_limit.expression
                if isinstance(limit_val_expr, exp.Literal) and limit_val_expr.is_int:
                    current_val = int(limit_val_expr.this)
                    if current_val > self.max_row_limit:
                        target_select.set("limit", exp.Limit(expression=exp.Literal.number(self.max_row_limit)))
                        limit_applied = self.max_row_limit
                    else:
                        limit_applied = current_val
                else:
                    target_select.set("limit", exp.Limit(expression=exp.Literal.number(self.max_row_limit)))
                    limit_applied = self.max_row_limit
            except Exception:
                target_select.set("limit", exp.Limit(expression=exp.Literal.number(self.max_row_limit)))
                limit_applied = self.max_row_limit

        # 6. Transpile back to SQL
        sanitized_sql = expr.sql(dialect=self.dialect)

        audit_meta = {
            "ast_validated": True,
            "blocked_keywords_checked": True,
            "single_statement_verified": True,
            "row_limit_applied": limit_applied,
            "timeout_seconds": settings.QUERY_TIMEOUT_SECONDS,
            "original_sql": sql,
            "final_sql": sanitized_sql,
            "risk_level": "SAFE"
        }

        return sanitized_sql, audit_meta


# Global guardrail instance
guardrail = SQLGuardrail()
