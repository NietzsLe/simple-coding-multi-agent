"""
Application configuration management.

Loads from environment variables using Pydantic Settings v2.
"""

from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment."""
    
    # App
    app_name: str = "local-first-api"
    app_env: str = Field(default="development", alias="APP_ENV")
    app_debug: bool = Field(default=True, alias="APP_DEBUG")
    app_log_level: str = Field(default="INFO", alias="APP_LOG_LEVEL")
    
    # API
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    api_workers: int = Field(default=4, alias="API_WORKERS")
    api_reload: bool = Field(default=True, alias="API_RELOAD")
    
    # Database
    database_url: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/local_first_db",
        alias="DATABASE_URL"
    )
    database_echo: bool = Field(default=False, alias="DATABASE_ECHO")
    database_pool_size: int = Field(default=10, alias="DATABASE_POOL_SIZE")
    database_max_overflow: int = Field(default=20, alias="DATABASE_MAX_OVERFLOW")
    database_pool_recycle: int = Field(default=3600, alias="DATABASE_POOL_RECYCLE")
    
    # Redis
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        alias="REDIS_URL"
    )
    redis_timeout: int = Field(default=5, alias="REDIS_TIMEOUT")
    
    # LangGraph & OpenHands
    langgraph_api_url: str = Field(
        default="http://localhost:8001",
        alias="LANGGRAPH_API_URL"
    )
    openhands_server_url: str = Field(
        default="http://localhost:3000",
        alias="OPENHANDS_SERVER_URL"
    )
    
    # Observability
    otel_enabled: bool = Field(default=True, alias="OTEL_ENABLED")
    otel_exporter_otlp_endpoint: str = Field(
        default="http://localhost:4317",
        alias="OTEL_EXPORTER_OTLP_ENDPOINT"
    )
    otel_service_name: str = Field(default="local-control-api", alias="OTEL_SERVICE_NAME")
    
    # Defaults
    default_workspace_profile: str = Field(
        default="default",
        alias="DEFAULT_WORKSPACE_PROFILE"
    )
    default_quality_check_profile: str = Field(
        default="standard",
        alias="DEFAULT_QUALITY_CHECK_PROFILE"
    )
    default_sync_policy: str = Field(default="local_only", alias="DEFAULT_SYNC_POLICY")
    default_job_timeout_minutes: int = Field(
        default=30,
        alias="DEFAULT_JOB_TIMEOUT_MINUTES"
    )
    
    # Auth (v1: minimal)
    auth_enabled: bool = Field(default=False, alias="AUTH_ENABLED")
    auth_secret_key: Optional[str] = Field(default=None, alias="AUTH_SECRET_KEY")
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # Ignore unknown env vars


def get_settings() -> Settings:
    """Get application settings."""
    return Settings()


# Singleton instance
settings = get_settings()
