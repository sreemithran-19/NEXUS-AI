"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "NEXUS AI"
    app_env: str = "development"
    debug: bool = True
    log_level: str = "INFO"
    frontend_origin: str = "http://localhost:3000"

    # Database and model provider settings are backend-only.
    database_url: str = "postgresql+asyncpg://nexus_user:local_dev_only@localhost:5432/nexus"
    openai_api_key: str = ""
    openai_model: str = ""
    openai_timeout_seconds: float = 60.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached settings instance."""
    return Settings()
