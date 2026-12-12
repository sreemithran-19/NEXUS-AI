"""Optional OpenAI embeddings for semantic memory retrieval.

Embedding failures are deliberately non-fatal: NEXUS keeps lexical memory
retrieval available when credentials, network access, or the embedding API
are unavailable.
"""

import logging
from typing import Any

from openai import AsyncOpenAI

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)
EMBEDDING_DIMENSIONS = 1536


async def embed_text(
    text: str,
    settings: Settings | None = None,
    client: Any | None = None,
) -> list[float] | None:
    """Return a fixed-size embedding, or None when embeddings are unavailable."""
    resolved_settings = settings or get_settings()
    if (
        not resolved_settings.memory_embeddings_enabled
        or not resolved_settings.openai_api_key
        or not text.strip()
    ):
        return None

    owns_client = client is None
    sdk_client = client or AsyncOpenAI(
        api_key=resolved_settings.openai_api_key,
        timeout=resolved_settings.openai_timeout_seconds,
    )

    try:
        response = await sdk_client.embeddings.create(
            model=resolved_settings.openai_embedding_model,
            input=text.strip()[:12000],
        )
        vector = response.data[0].embedding
        if len(vector) != EMBEDDING_DIMENSIONS:
            logger.warning(
                "Embedding model returned %s dimensions; NEXUS expects %s. "
                "Semantic retrieval is skipped for this record.",
                len(vector),
                EMBEDDING_DIMENSIONS,
            )
            return None
        return [float(value) for value in vector]
    except Exception:
        logger.warning(
            "OpenAI embedding request failed; lexical memory retrieval remains available.",
            exc_info=True,
        )
        return None
    finally:
        if owns_client:
            await sdk_client.close()
