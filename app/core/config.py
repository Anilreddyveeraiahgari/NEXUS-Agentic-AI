from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "NEXUS-Agentic-AI"
    app_version: str = "0.1.0"
    app_env: Literal[
        "development", "testing", "production"
    ] = "development"
    debug: bool = False

    # API
    api_host: str = "127.0.0.1"
    api_port: int = Field(default=8001, ge=1, le=65535)

    # Ollama
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:4b"
    llm_temperature: float = Field(default=0.1, ge=0, le=2)
    llm_timeout: int = Field(default=180, gt=0)

    # Database
    database_url: str = "sqlite+aiosqlite:///./data/nexus.db"
    checkpoint_db: str = "./data/checkpoints.db"

    # Agents
    max_agent_steps: int = Field(default=15, gt=0)
    max_retries: int = Field(default=3, ge=0)

    # Safety
    enable_guardrails: bool = True
    enable_hitl: bool = True

    # Observability
    log_level: str = "INFO"
    enable_metrics: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
