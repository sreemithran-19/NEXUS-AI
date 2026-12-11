"""FastAPI dependencies for the NEXUS model provider registry."""

from functools import lru_cache

from app.core.config import get_settings
from app.providers.base import ModelProvider
from app.providers.claude_provider import ClaudeProvider
from app.providers.openai_provider import OpenAIProvider
from app.providers.perplexity_provider import PerplexityProvider


@lru_cache
def get_provider_registry() -> dict[str, ModelProvider]:
    """Return the configured provider adapters keyed by UI/API provider name."""
    settings = get_settings()
    return {
        "openai": OpenAIProvider(settings=settings),
        "claude": ClaudeProvider(settings=settings),
        "perplexity": PerplexityProvider(settings=settings),
    }


def get_provider_status() -> list[dict[str, object]]:
    """Expose safe availability metadata without returning credentials."""
    settings = get_settings()
    return [
        {
            "id": "openai",
            "name": "OpenAI",
            "configured": bool(settings.openai_api_key and settings.openai_model),
            "default": settings.default_provider == "openai",
        },
        {
            "id": "claude",
            "name": "Claude",
            "configured": bool(settings.anthropic_api_key and settings.anthropic_model),
            "default": settings.default_provider == "claude",
        },
        {
            "id": "perplexity",
            "name": "Perplexity Research",
            "configured": bool(settings.perplexity_api_key),
            "default": settings.default_provider == "perplexity",
        },
    ]
