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
    default_provider: str = "openai"

    openai_api_key: str = ""
    openai_model: str = ""
    openai_embedding_model: str = "text-embedding-3-small"
    memory_embeddings_enabled: bool = False
    openai_timeout_seconds: float = 60.0

    anthropic_api_key: str = ""
    anthropic_model: str = ""
    anthropic_timeout_seconds: float = 60.0
    anthropic_max_tokens: int = 4096

    perplexity_api_key: str = ""
    perplexity_effort: str = "fast"
    perplexity_timeout_seconds: float = 90.0
    perplexity_max_output_tokens: int = 4096

    # n8n webhook definitions live in backend/.env as JSON. Webhook URLs
    # are server-side configuration and are never returned to the browser.
    n8n_enabled: bool = False
    n8n_webhooks_json: str = "{}"
    n8n_timeout_seconds: float = 30.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached settings instance."""
    return Settings()
