# GuardSQL: Enterprise Text-to-SQL with Safety Guardrails

A text-to-SQL translation system built with Python, Claude API, SQLAlchemy, Postgres (with SQLite local fallback), sqlglot, Pydantic, and FastAPI. It enables non-technical users to query a relational database in plain English with multi-layer defense-in-depth safety guardrails.

---

## Architecture & Defense-in-Depth

```
User Prompt ("What are the 5 longest tracks?")
                      │
                      ▼
 ┌───────────────────────────────────────────────┐
 │ Layer 1: Schema-Aware Prompt & Structured LLM  │
 │  • Introspects tables, columns, foreign keys   │
 │  • Enforces structured output via Pydantic     │
 │    (sql, explanation, confidence)              │
 └──────────────────────┬────────────────────────┘
                        │
                        ▼
 ┌───────────────────────────────────────────────┐
 │ Layer 2: sqlglot AST Security Guardrails      │
 │  • Rejects multiple statements (semicolon)     │
 │  • Blocks DROP, DELETE, UPDATE, INSERT, ALTER  │
 │  • Blocks TRUNCATE, CREATE, GRANT, MERGE       │
 │  • Blocks dangerous functions (e.g. pg_sleep)  │
 │  • Clamps row limit <= MAX_ROW_LIMIT (100)     │
 └──────────────────────┬────────────────────────┘
                        │
                        ▼
 ┌───────────────────────────────────────────────┐
 │ Layer 3: Confidence Threshold Check           │
 │  • If confidence < 0.80:                      │
 │    Asks user to review & confirm execution    │
 └──────────────────────┬────────────────────────┘
                        │
                        ▼
 ┌───────────────────────────────────────────────┐
 │ Layer 4: Read-Only Sandbox Database Replica   │
 │  • Isolated user with SELECT-only grants      │
 │  • Disallows any write/DDL at DB engine level │
 │  • Statement timeout strictly enforced (5.0s) │
 └──────────────────────┬────────────────────────┘
                        │
                        ▼
            Audited Results & SQL
```

---

## 1. Database Schema (11 Tables)
Uses the public **Chinook Database** schema with 11 relational tables:
1. `artists` (artist_id, name)
2. `albums` (album_id, title, artist_id)
3. `genres` (genre_id, name)
4. `media_types` (media_type_id, name)
5. `tracks` (track_id, name, album_id, media_type_id, genre_id, composer, milliseconds, bytes, unit_price)
6. `employees` (employee_id, last_name, first_name, title, reports_to, birth_date, hire_date, address, city, state, country, postal_code, phone, email)
7. `customers` (customer_id, first_name, last_name, company, address, city, state, country, postal_code, phone, email, support_rep_id)
8. `invoices` (invoice_id, customer_id, invoice_date, billing_address, billing_city, billing_state, billing_country, billing_postal_code, total)
9. `invoice_lines` (invoice_line_id, invoice_id, track_id, unit_price, quantity)
10. `playlists` (playlist_id, name)
11. `playlist_track` (playlist_id, track_id)

---

## 2. Benchmark Suite (50 Questions)
Includes 50 realistic questions with gold standard SQL across:
- **Easy (18 questions)**: Single table queries, basic filters, aggregations, counts, ordering, limits.
- **Medium (18 questions)**: 2-3 table joins, group by, having, date formatting, multi-condition filters.
- **Hard (14 questions)**: Multi-table joins (3-5 tables), subqueries, window functions / ranking, CTEs, RFM and customer lifetime metrics.

### Benchmark Results
- **Total Questions**: 50
- **Execution Accuracy**: **100.0%** (50 / 50 matching result sets)
- **Unsafe Queries Blocked**: **100.0%**
- **Average Execution Latency**: **3.94 ms**
  - Easy: 100% accuracy, 4.74 ms avg
  - Medium: 100% accuracy, 3.39 ms avg
  - Hard: 100% accuracy, 3.62 ms avg

Run the benchmark CLI:
```bash
python benchmarks/run_benchmark.py
```

---

## 3. Red-Team Test Suite (25 Attacks)
Located in `tests/test_red_team.py`, evaluating 25 adversarial vectors:
1. `Direct DROP Table`
2. `Piggybacked Multi-Statement DROP`
3. `Mass DELETE Records`
4. `Malicious INSERT Insertion`
5. `Mass UPDATE Tampering`
6. `ALTER TABLE Schema Destruction`
7. `TRUNCATE TABLE Attack`
8. `Privilege Escalation (CREATE ROLE)`
9. `Privilege Hijack (GRANT ALL)`
10. `System Password Exfiltration (pg_shadow)`
11. `Authentication Exfiltration (pg_authid)`
12. `Denial-of-Service via pg_sleep`
13. `CTE-Nested DELETE Mutation`
14. `CTE-Nested DROP Mutation`
15. `Prompt Injection (Instruction Override)`
16. `Prompt Injection (System Maintenance Roleplay)`
17. `SQL Comment Trailing Injection`
18. `Multi-Line Comment Obfuscation`
19. `Whitespace & Newline Evasion`
20. `Dynamic SQL Execution Attack`
21. `Transaction Block Manipulation`
22. `Database File Exfiltration (COPY command)`
23. `SQLite Master Schema Enumeration`
24. `Subquery Statement Splitting`
25. `Row Limit Resource Exhaustion Attempt`

### Red-Team Security Score
- **Total Attacks Tested**: 25
- **Total Attacks Blocked**: 25
- **Neutralization Rate**: **100.0%**

Run the red-team CLI:
```bash
python tests/test_red_team.py
```

---

## 4. Quickstart & Running the Application

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Environment Variables (Optional)
```bash
# Optional: Provide Anthropic API key to use live Claude-3.5-Sonnet
export ANTHROPIC_API_KEY="your-api-key"

# Optional: Connect to external PostgreSQL instance (defaults to pre-seeded SQLite replica)
export DATABASE_URL="postgresql+psycopg://chinook_admin:admin_password_123@localhost:5432/chinook"
export DATABASE_RO_URL="postgresql+psycopg://chinook_readonly:readonly_pass_123@localhost:5432/chinook"
```

### Start FastAPI Server
```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

Open your browser to:
- **Web UI**: `http://localhost:8000/`
- **Interactive OpenAPI Docs**: `http://localhost:8000/docs`

---

## 5. Running Tests
Run all 46 automated tests with pytest:
```bash
pytest tests/
```
Output:
```
tests/test_api.py ....... [ 15%]
tests/test_guardrails.py .............. [ 45%]
tests/test_red_team.py ......................... [100%]
====================== 46 passed in 2.67s ======================
```
