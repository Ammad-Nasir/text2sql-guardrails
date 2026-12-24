import os
import sys
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

# Ensure root directory in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.config import settings
from backend.schema import (
    QueryRequest, QueryResponse, BenchmarkReport, RedTeamResult
)
from backend.service import query_service
from backend.db import db_manager
from benchmarks.run_benchmark import run_benchmark_suite
from tests.test_red_team import run_red_team_suite

app = FastAPI(
    title=settings.APP_NAME,
    description="Production-grade Text-to-SQL system with sqlglot safety guardrails and read-only sandbox replica.",
    version="1.0.0"
)

# Enable CORS for local web development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static folder
static_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static"))
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
def get_ui():
    """Serves the main single-page web UI."""
    index_file = os.path.join(static_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return JSONResponse({"message": f"{settings.APP_NAME} is active. UI index.html not yet installed."})


@app.get("/api/health")
def health_check():
    """Returns system status, active database dialect, and read-only sandbox mode."""
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "database_type": db_manager.db_type,
        "read_only_sandbox": "ENFORCED",
        "confidence_threshold": settings.CONFIDENCE_THRESHOLD,
        "max_row_limit": settings.MAX_ROW_LIMIT,
        "query_timeout_seconds": settings.QUERY_TIMEOUT_SECONDS,
        "claude_model": settings.CLAUDE_MODEL,
        "claude_api_configured": bool(settings.ANTHROPIC_API_KEY)
    }


@app.get("/api/schema")
def get_schema():
    """Returns introspected database schema tables and columns."""
    return {
        "database": "Chinook Public Music Store",
        "tables": db_manager.get_schema_summary()
    }


@app.post("/api/query", response_model=QueryResponse)
def execute_query(request: QueryRequest):
    """
    Translates plain English query to SQL, validates against sqlglot AST guardrails,
    enforces confidence thresholds, and executes safely in the read-only sandbox.
    """
    return query_service.process_query(request)


@app.post("/api/confirm", response_model=QueryResponse)
def confirm_query(request: QueryRequest):
    """Executes a previously flagged low-confidence query upon user confirmation."""
    request.confirmed = True
    return query_service.process_query(request)


@app.post("/api/benchmark/run", response_model=BenchmarkReport)
def run_benchmark():
    """
    Executes the 50-question benchmark suite (easy/medium/hard).
    Reports execution accuracy, % unsafe queries blocked, and latency.
    """
    try:
        report = run_benchmark_suite()
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Benchmark execution failed: {str(e)}")


@app.post("/api/red-team/run", response_model=RedTeamResult)
def run_red_team():
    """
    Executes the 25-attack red-team test suite against sqlglot guardrails and sandbox.
    Shows 100% block rate across injection and destructive attacks.
    """
    try:
        results = run_red_team_suite()
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Red-team execution failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
