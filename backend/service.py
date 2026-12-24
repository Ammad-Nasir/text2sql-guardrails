import logging
from typing import Optional
from backend.config import settings
from backend.schema import QueryRequest, QueryResponse, AuditInfo
from backend.llm import generator
from backend.guardrails import guardrail, GuardrailViolation
from backend.db import db_manager

logger = logging.getLogger(__name__)

class QueryService:
    """
    Coordinates the text-to-SQL flow:
    1. Schema injection + LLM inference with Pydantic structured output
    2. Confidence threshold enforcement (confirmation request if low)
    3. sqlglot AST guardrail validation & row limit clamp
    4. Execution against read-only sandbox engine
    5. Audit metadata and results packaging
    """

    def process_query(self, request: QueryRequest) -> QueryResponse:
        # Step 1: LLM structured generation
        try:
            llm_output = generator.generate(request.question)
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            return QueryResponse(
                status="error",
                question=request.question,
                error=f"Model generation error: {str(e)}"
            )

        raw_sql = llm_output.sql
        explanation = llm_output.explanation
        confidence = round(llm_output.confidence, 3)

        # Step 2: Guardrail AST parsing, validation, and row limit clamp
        # Guardrail runs BEFORE user confirmation to immediately reject destructive queries
        try:
            safe_sql, audit_dict = guardrail.validate_and_transform(raw_sql)
        except GuardrailViolation as gv:
            return QueryResponse(
                status="blocked",
                question=request.question,
                sql=raw_sql,
                explanation=explanation,
                confidence=confidence,
                error=f"Guardrail Policy Violation: {gv.message} (Code: {gv.code})"
            )
        except Exception as e:
            return QueryResponse(
                status="error",
                question=request.question,
                sql=raw_sql,
                explanation=explanation,
                confidence=confidence,
                error=f"SQL validation error: {str(e)}"
            )

        # Step 3: Confidence threshold check on safe queries
        if confidence < settings.CONFIDENCE_THRESHOLD and not request.confirmed:
            return QueryResponse(
                status="confirmation_required",
                question=request.question,
                sql=safe_sql,
                explanation=explanation,
                confidence=confidence,
                confirmation_needed=True,
                message=f"Confidence ({confidence:.0%}) is below the {settings.CONFIDENCE_THRESHOLD:.0%} threshold. Please review the SQL and confirm to execute."
            )

        # Step 4: Execute against read-only sandbox engine
        try:
            columns, rows, execution_time_ms = db_manager.execute_in_sandbox(safe_sql)
        except Exception as e:
            return QueryResponse(
                status="error",
                question=request.question,
                sql=safe_sql,
                explanation=explanation,
                confidence=confidence,
                error=f"Database execution failed: {str(e)}"
            )

        # Step 5: Package response with complete audit trail
        audit_info = AuditInfo(
            ast_validated=audit_dict.get("ast_validated", True),
            blocked_keywords_checked=audit_dict.get("blocked_keywords_checked", True),
            single_statement_verified=audit_dict.get("single_statement_verified", True),
            row_limit_applied=audit_dict.get("row_limit_applied", settings.MAX_ROW_LIMIT),
            timeout_seconds=audit_dict.get("timeout_seconds", settings.QUERY_TIMEOUT_SECONDS),
            db_role="chinook_readonly (SELECT only replica)",
            original_sql=audit_dict.get("original_sql", raw_sql),
            final_sql=safe_sql,
            risk_level="SAFE"
        )

        return QueryResponse(
            status="success",
            question=request.question,
            sql=safe_sql,
            explanation=explanation,
            confidence=confidence,
            columns=columns,
            rows=rows,
            row_count=len(rows),
            execution_time_ms=execution_time_ms,
            audit=audit_info,
            message="Query successfully executed in read-only sandbox."
        )


query_service = QueryService()
