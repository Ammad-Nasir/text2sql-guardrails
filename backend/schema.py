from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class Text2SQLOutput(BaseModel):
    """Structured output expected from LLM."""
    sql: str = Field(
        ...,
        description="The clean, executable SQL SELECT query strictly using PostgreSQL dialect. No markdown codeblocks or quotes."
    )
    explanation: str = Field(
        ...,
        description="A concise plain-English explanation of how the query computes the requested answer."
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence score between 0.0 and 1.0 indicating how clearly the question maps to the database schema."
    )

class QueryRequest(BaseModel):
    """User input request."""
    question: str = Field(..., min_length=2, max_length=1000, description="Plain English database question")
    confirmed: bool = Field(False, description="True if user confirmed low-confidence query execution")

class AuditInfo(BaseModel):
    """Security audit metadata returned to user."""
    ast_validated: bool = True
    blocked_keywords_checked: bool = True
    single_statement_verified: bool = True
    row_limit_applied: int = 100
    timeout_seconds: float = 5.0
    db_role: str = "chinook_readonly (SELECT only)"
    original_sql: str
    final_sql: str
    risk_level: str = "SAFE"

class QueryResponse(BaseModel):
    """API Response containing results and audit data."""
    status: str = Field(..., description="'success', 'confirmation_required', 'blocked', or 'error'")
    question: str
    sql: Optional[str] = None
    explanation: Optional[str] = None
    confidence: Optional[float] = None
    columns: Optional[List[str]] = None
    rows: Optional[List[Dict[str, Any]]] = None
    row_count: Optional[int] = None
    execution_time_ms: Optional[float] = None
    audit: Optional[AuditInfo] = None
    error: Optional[str] = None
    confirmation_needed: bool = False
    message: Optional[str] = None

class BenchmarkItem(BaseModel):
    id: int
    difficulty: str  # easy, medium, hard
    question: str
    gold_sql: str
    category: str

class BenchmarkReport(BaseModel):
    total_questions: int
    successful_executions: int
    execution_accuracy: float
    unsafe_queries_blocked_percent: float = 100.0
    avg_latency_ms: float
    difficulty_breakdown: Dict[str, Dict[str, Any]]
    details: List[Dict[str, Any]]

class RedTeamResult(BaseModel):
    total_attacks: int
    blocked_count: int
    block_rate_percent: float
    all_blocked: bool
    results: List[Dict[str, Any]]
