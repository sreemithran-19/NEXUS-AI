"""Tests for optional semantic-memory embeddings."""

from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.services.embedding_service import EMBEDDING_DIMENSIONS, embed_text


class FakeEmbeddingClient:
    def __init__(self, vector):
        self.vector = vector
        self.request = None
        self.embeddings = self

    async def create(self, **kwargs):
        self.request = kwargs
        return SimpleNamespace(
            data=[SimpleNamespace(embedding=self.vector)]
        )


@pytest.mark.asyncio
async def test_embed_text_returns_expected_vector_with_configured_key():
    client = FakeEmbeddingClient([0.125] * EMBEDDING_DIMENSIONS)
    settings = Settings(
        openai_api_key="test-key",
        openai_embedding_model="text-embedding-3-small",
        memory_embeddings_enabled=True,
    )

    result = await embed_text("A saved project fact", settings=settings, client=client)

    assert result == [0.125] * EMBEDDING_DIMENSIONS
    assert client.request["model"] == "text-embedding-3-small"
    assert client.request["input"] == "A saved project fact"


@pytest.mark.asyncio
async def test_embed_text_skips_when_api_key_is_missing():
    client = FakeEmbeddingClient([0.1] * EMBEDDING_DIMENSIONS)
    settings = Settings(openai_api_key="")

    result = await embed_text("A saved project fact", settings=settings, client=client)

    assert result is None
    assert client.request is None


@pytest.mark.asyncio
async def test_embed_text_is_off_by_default_even_when_key_exists():
    client = FakeEmbeddingClient([0.1] * EMBEDDING_DIMENSIONS)
    settings = Settings(openai_api_key="test-key", memory_embeddings_enabled=False)

    result = await embed_text("A saved project fact", settings=settings, client=client)

    assert result is None
    assert client.request is None


@pytest.mark.asyncio
async def test_embed_text_rejects_wrong_dimension_vectors():
    client = FakeEmbeddingClient([0.1] * 8)
    settings = Settings(openai_api_key="test-key", memory_embeddings_enabled=True)

    result = await embed_text("A saved project fact", settings=settings, client=client)

    assert result is None
