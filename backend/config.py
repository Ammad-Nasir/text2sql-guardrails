import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_NAME: str = "GuardSQL - Safe Text-to-SQL Engine"
    CONFIDENCE_THRESHOLD: float = 0.80
    MAX_ROW_LIMIT: int = 100
    QUERY_TIMEOUT_SECONDS: float = 5.0
    
    # DB configuration
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./chinook.db")
    DATABASE_RO_URL: str = os.getenv("DATABASE_RO_URL", "")
    
    # Claude API
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    CLAUDE_MODEL: str = os.getenv("CLAUDE_MODEL", "claude-3-5-sonnet-20241022")
    
    model_config = SettingsConfigDict(env_file=".env", extra="allow")

settings = Settings()
