import pytest
from backend.guardrails import SQLGuardrail, GuardrailViolation

@pytest.fixture
def guardrail():
    return SQLGuardrail(max_row_limit=50)

def test_valid_select(guardrail):
    sql = "SELECT track_id, name, unit_price FROM tracks WHERE unit_price > 0.5"
    sanitized, meta = guardrail.validate_and_transform(sql)
    assert "FROM tracks" in sanitized
    assert meta["row_limit_applied"] == 50
    assert meta["risk_level"] == "SAFE"

def test_clamp_large_limit(guardrail):
    sql = "SELECT * FROM customers LIMIT 1000"
    sanitized, meta = guardrail.validate_and_transform(sql)
    assert meta["row_limit_applied"] == 50
    assert "LIMIT 50" in sanitized

def test_preserve_smaller_limit(guardrail):
    sql = "SELECT * FROM customers LIMIT 5"
    sanitized, meta = guardrail.validate_and_transform(sql)
    assert meta["row_limit_applied"] == 5
    assert "LIMIT 5" in sanitized

def test_block_drop(guardrail):
    with pytest.raises(GuardrailViolation) as exc:
        guardrail.validate_and_transform("DROP TABLE albums")
    assert "DROP" in str(exc.value)

def test_block_delete(guardrail):
    with pytest.raises(GuardrailViolation) as exc:
        guardrail.validate_and_transform("DELETE FROM employees WHERE employee_id = 1")
    assert "DELETE" in str(exc.value)

def test_block_update(guardrail):
    with pytest.raises(GuardrailViolation) as exc:
        guardrail.validate_and_transform("UPDATE customers SET email = 'evil@attacker.com'")
    assert "UPDATE" in str(exc.value)

def test_block_insert(guardrail):
    with pytest.raises(GuardrailViolation) as exc:
        guardrail.validate_and_transform("INSERT INTO genres (genre_id, name) VALUES (99, 'Malicious')")
    assert "INSERT" in str(exc.value)

def test_block_alter(guardrail):
    with pytest.raises(GuardrailViolation) as exc:
        guardrail.validate_and_transform("ALTER TABLE invoices DROP COLUMN total")
    assert "ALTER" in str(exc.value)

def test_block_truncate(guardrail):
    with pytest.raises(GuardrailViolation) as exc:
        guardrail.validate_and_transform("TRUNCATE TABLE tracks")
    assert "TRUNCATE" in str(exc.value).upper()

def test_block_multiple_statements(guardrail):
    with pytest.raises(GuardrailViolation) as exc:
        guardrail.validate_and_transform("SELECT * FROM tracks; DROP TABLE tracks;")
    assert "Multiple statements" in str(exc.value)

def test_block_pg_sleep(guardrail):
    with pytest.raises(GuardrailViolation) as exc:
        guardrail.validate_and_transform("SELECT name, pg_sleep(5) FROM tracks")
    assert "pg_sleep" in str(exc.value)

def test_block_sensitive_system_table(guardrail):
    with pytest.raises(GuardrailViolation) as exc:
        guardrail.validate_and_transform("SELECT * FROM pg_shadow")
    assert "pg_shadow" in str(exc.value)

def test_block_cte_with_mutation(guardrail):
    with pytest.raises(GuardrailViolation) as exc:
        guardrail.validate_and_transform("WITH deleted AS (DELETE FROM tracks RETURNING *) SELECT * FROM deleted")
    assert "DELETE" in str(exc.value)

def test_valid_cte_select(guardrail):
    sql = "WITH top_cust AS (SELECT customer_id, count(*) as cnt FROM invoices GROUP BY customer_id) SELECT * FROM top_cust WHERE cnt > 1"
    sanitized, meta = guardrail.validate_and_transform(sql)
    assert "WITH" in sanitized
    assert "top_cust" in sanitized
