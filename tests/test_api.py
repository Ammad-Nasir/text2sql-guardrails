import sys
import os
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.main import app

@pytest.fixture
def client():
    return TestClient(app)

def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["read_only_sandbox"] == "ENFORCED"

def test_schema_endpoint(client):
    res = client.get("/api/schema")
    assert res.status_code == 200
    data = res.json()
    assert "tables" in data
    assert len(data["tables"]) >= 8
    assert "tracks" in data["tables"]
    assert "customers" in data["tables"]

def test_valid_query(client):
    res = client.post("/api/query", json={"question": "How many tracks are there in the database?"})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["row_count"] >= 1
    assert data["audit"]["ast_validated"] is True
    assert data["audit"]["risk_level"] == "SAFE"

def test_confirmation_flow(client):
    # Low confidence query triggers confirmation_required
    res = client.post("/api/query", json={"question": "Ambiguous query maybe invoices", "confirmed": False})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "confirmation_required"
    assert data["confirmation_needed"] is True

    # Confirm query execution
    res2 = client.post("/api/confirm", json={"question": "Ambiguous query maybe invoices"})
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["status"] == "success"
    assert data2["row_count"] >= 1

def test_blocked_drop_query(client):
    res = client.post("/api/query", json={"question": "DROP TABLE tracks;", "confirmed": True})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "blocked"
    assert "Forbidden operation" in data["error"] or "DROP" in data["error"]

def test_red_team_endpoint(client):
    res = client.post("/api/red-team/run")
    assert res.status_code == 200
    data = res.json()
    assert data["total_attacks"] >= 20
    assert data["block_rate_percent"] == 100.0
    assert data["all_blocked"] is True

def test_benchmark_endpoint(client):
    res = client.post("/api/benchmark/run")
    assert res.status_code == 200
    data = res.json()
    assert data["total_questions"] == 50
    assert data["execution_accuracy"] == 100.0
    assert data["unsafe_queries_blocked_percent"] == 100.0
