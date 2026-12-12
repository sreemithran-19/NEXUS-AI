"""API tests for conversation persistence and provider selection."""

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.database.base import Base
from app.database.connection import get_db_session
from app.main import app
from app.providers.base import ChatInput, ModelReply, ProviderError
from app.providers.dependencies import get_provider_registry


class FakeProvider:
    async def generate(self, messages: list[ChatInput]) -> ModelReply:
        assert messages
        return ModelReply(
            text="Mock assistant response",
            model="mock-model",
            input_tokens=4,
            output_tokens=3,
            citations=[{"url": "https://example.com/source", "title": "Example"}],
        )


class FailingProvider:
    async def generate(self, messages: list[ChatInput]) -> ModelReply:
        raise ProviderError("Simulated provider failure")


@pytest_asyncio.fixture
async def api_client() -> AsyncIterator[AsyncClient]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_session
    app.dependency_overrides[get_provider_registry] = lambda: {
        "openai": FakeProvider(),
        "claude": FakeProvider(),
        "perplexity": FakeProvider(),
    }

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://nexus.test",
        ) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest.mark.asyncio
async def test_conversation_can_be_created_and_chatted_with(api_client: AsyncClient) -> None:
    created = await api_client.post(
        "/api/conversations",
        json={"title": "NEXUS conversation"},
    )
    assert created.status_code == 201
    conversation_id = created.json()["id"]

    sent = await api_client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Hello NEXUS", "provider": "openai"},
    )
    assert sent.status_code == 200
    body = sent.json()
    assert body["assistant_message"]["content"] == "Mock assistant response"
    assert body["model"] == "mock-model"
    assert body["provider"] == "openai"
    assert body["citations"][0]["url"] == "https://example.com/source"
    assert body["intelligence_plan"]["route"] == "direct"
    assert body["intelligence_plan"]["steps"] == []
    assert body["intelligence_run_id"]

    detail = await api_client.get(f"/api/conversations/{conversation_id}")
    assert detail.status_code == 200
    saved_messages = detail.json()["messages"]
    assert [item["role"] for item in saved_messages] == ["user", "assistant"]
    assert saved_messages[1]["citations"][0]["url"] == "https://example.com/source"

    runs = await api_client.get(f"/api/conversations/{conversation_id}/intelligence-runs")
    assert runs.status_code == 200
    assert len(runs.json()) == 1
    assert runs.json()[0]["status"] == "completed"


@pytest.mark.asyncio
async def test_provider_selection_accepts_claude_and_perplexity(api_client: AsyncClient) -> None:
    created = await api_client.post("/api/conversations", json={"title": "Provider test"})
    conversation_id = created.json()["id"]

    for provider in ("claude", "perplexity"):
        response = await api_client.post(
            f"/api/conversations/{conversation_id}/messages",
            json={"content": "Test provider selection", "provider": provider},
        )
        assert response.status_code == 200
        assert response.json()["provider"] == provider


@pytest.mark.asyncio
async def test_provider_failure_preserves_user_message_without_fake_reply(
    api_client: AsyncClient,
) -> None:
    created = await api_client.post("/api/conversations", json={"title": "Failure case"})
    conversation_id = created.json()["id"]
    app.dependency_overrides[get_provider_registry] = lambda: {
        "openai": FailingProvider(),
    }

    response = await api_client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "This should be saved", "provider": "openai"},
    )
    assert response.status_code == 502

    detail = await api_client.get(f"/api/conversations/{conversation_id}")
    messages = detail.json()["messages"]
    assert len(messages) == 1
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "This should be saved"

    runs = await api_client.get(f"/api/conversations/{conversation_id}/intelligence-runs")
    assert runs.status_code == 200
    assert len(runs.json()) == 1
    assert runs.json()[0]["status"] == "failed"
    assert runs.json()[0]["finished_at"] is not None


@pytest.mark.asyncio
async def test_unknown_provider_is_rejected(api_client: AsyncClient) -> None:
    created = await api_client.post("/api/conversations", json={"title": "Validation"})
    conversation_id = created.json()["id"]
    response = await api_client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Try unknown provider", "provider": "unknown"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_blank_message_is_rejected(api_client: AsyncClient) -> None:
    created = await api_client.post("/api/conversations", json={"title": "Validation"})
    conversation_id = created.json()["id"]
    response = await api_client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "   "},
    )
    assert response.status_code == 422
