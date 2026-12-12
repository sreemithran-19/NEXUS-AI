"""API tests for memory creation, capture, confirmation, retrieval, and deletion."""

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.database.base import Base
from app.database.connection import get_db_session
from app.database.models import Conversation, Message
from app.main import app
from app.services.memory_service import reindex_missing_memory_embeddings, retrieve_relevant_memories


@pytest_asyncio.fixture
async def test_session_factory():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_session
    try:
        yield session_factory
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest_asyncio.fixture
async def api_client(test_session_factory) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://nexus.test",
    ) as client:
        yield client


@pytest.mark.asyncio
async def test_memory_can_be_created_searched_updated_and_deleted(
    api_client: AsyncClient,
) -> None:
    created = await api_client.post(
        "/api/memories",
        json={
            "title": "ChangeFlow approval delay",
            "content": "Manual approval delays are the primary workflow problem.",
            "category": "decision",
            "project_key": "ChangeFlow",
        },
    )
    assert created.status_code == 201
    memory = created.json()
    assert memory["status"] == "tentative"
    memory_id = memory["id"]

    search = await api_client.get(
        "/api/memories",
        params={"q": "approval delay", "project_key": "ChangeFlow"},
    )
    assert search.status_code == 200
    assert len(search.json()) == 1

    updated = await api_client.patch(
        f"/api/memories/{memory_id}",
        json={"status": "confirmed", "confidence": 0.95},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "confirmed"
    assert updated.json()["confidence"] == 0.95

    deleted = await api_client.delete(f"/api/memories/{memory_id}")
    assert deleted.status_code == 204
    missing = await api_client.get(f"/api/memories/{memory_id}")
    assert missing.status_code == 404


@pytest.mark.asyncio
async def test_conversation_message_can_be_saved_to_memory_and_is_idempotent(
    api_client: AsyncClient,
    test_session_factory,
) -> None:
    async with test_session_factory() as session:
        conversation = Conversation(title="EcoSentinel discussion")
        session.add(conversation)
        await session.flush()
        message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content="EcoSentinel combines terrain moisture and vibration evidence for landslide risk analysis.",
        )
        session.add(message)
        await session.commit()
        message_id = message.id
        conversation_id = conversation.id

    first = await api_client.post(
        f"/api/memories/from-message/{message_id}",
        json={"category": "project_fact", "project_key": "EcoSentinel"},
    )
    second = await api_client.post(
        f"/api/memories/from-message/{message_id}",
        json={"category": "project_fact", "project_key": "EcoSentinel"},
    )

    assert first.status_code == 201
    assert second.status_code == 201
    saved = first.json()
    assert saved["id"] == second.json()["id"]
    assert saved["source_type"] == "conversation"
    assert saved["source_message_id"] == str(message_id)
    assert saved["source_conversation_id"] == str(conversation_id)
    assert saved["status"] == "tentative"


@pytest.mark.asyncio
async def test_only_confirmed_memories_are_retrieved_for_chat_context(
    api_client: AsyncClient,
    test_session_factory,
) -> None:
    tentative = await api_client.post(
        "/api/memories",
        json={
            "title": "EcoSentinel moisture sensor idea",
            "content": "The moisture sensor is planned for the lower soil zone.",
            "category": "project_fact",
            "status": "tentative",
            "project_key": "EcoSentinel",
        },
    )
    confirmed = await api_client.post(
        "/api/memories",
        json={
            "title": "EcoSentinel vibration monitoring",
            "content": "The node also tracks ground vibration for landslide risk analysis.",
            "category": "project_fact",
            "status": "confirmed",
            "project_key": "EcoSentinel",
        },
    )
    assert tentative.status_code == 201
    assert confirmed.status_code == 201

    async with test_session_factory() as session:
        retrieved = await retrieve_relevant_memories(
            session,
            "EcoSentinel vibration landslide analysis",
        )

    assert len(retrieved) == 1
    assert str(retrieved[0].id) == confirmed.json()["id"]


@pytest.mark.asyncio
async def test_memory_rejects_blank_and_null_required_updates(
    api_client: AsyncClient,
) -> None:
    created = await api_client.post(
        "/api/memories",
        json={"title": "A valid memory", "content": "A useful fact."},
    )
    memory_id = created.json()["id"]

    blank = await api_client.patch(
        f"/api/memories/{memory_id}",
        json={"title": "   "},
    )
    null_content = await api_client.patch(
        f"/api/memories/{memory_id}",
        json={"content": None},
    )
    assert blank.status_code == 422
    assert null_content.status_code == 422



@pytest.mark.asyncio
async def test_memory_embeddings_can_be_backfilled_in_bounded_batches(
    api_client: AsyncClient,
    test_session_factory,
    monkeypatch,
) -> None:
    first = await api_client.post(
        "/api/memories",
        json={"title": "First record", "content": "A saved project decision."},
    )
    second = await api_client.post(
        "/api/memories",
        json={"title": "Second record", "content": "A saved learning note."},
    )
    assert first.status_code == 201
    assert second.status_code == 201

    async def fake_embed_text(value: str):
        assert value.startswith("Title:")
        return [0.25] * 1536

    import app.services.memory_service as memory_service

    monkeypatch.setattr(memory_service, "embed_text", fake_embed_text)

    async with test_session_factory() as session:
        first_batch = await reindex_missing_memory_embeddings(session, limit=1)
        second_batch = await reindex_missing_memory_embeddings(session, limit=1)

    assert first_batch == {"attempted": 1, "embedded": 1, "remaining": 1}
    assert second_batch == {"attempted": 1, "embedded": 1, "remaining": 0}



@pytest.mark.asyncio
async def test_memory_api_does_not_expose_internal_embedding_vectors(
    api_client: AsyncClient,
) -> None:
    created = await api_client.post(
        "/api/memories",
        json={"title": "Private vector", "content": "Internal embedding data stays backend-only."},
    )

    assert created.status_code == 201
    assert "embedding" not in created.json()
