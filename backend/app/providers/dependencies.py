"""FastAPI dependency for the configured model provider."""

from functools import lru_cache

from app.providers.openai_provider import OpenAIProvider


@lru_cache
 def _provider() -> OpenAIProvider:
    return OpenAIProvider()


def get_model_provider() -> OpenAIProvider:
    return _provider()
