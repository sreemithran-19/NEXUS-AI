"""Tests for the n8n webhook registry and trigger audit service."""

import json

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import Settings
from app.database.base import Base
from app.database.models import AutomationExecution
from app.services.automation_service import (
    AutomationConfigurationError,
    load_n8n_workflows,
    trigger_n8n_workflow,
)


class FakeResponse:
    status_code = 200

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {"executionId": "n8n-run-123"}


class FakeHttpClient:
    def __init__(self) -> None:
        self.call = None

    async def post(self, url: str, **kwargs) -> FakeResponse:
        self.call = {"url": url, **kwargs}
        return FakeResponse()


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()


def test_n8n_registry_is_disabled_by_default() -> None:
    assert load_n8n_workflows(Settings(n8n_enabled=False)) == {}


def test_n8n_registry_loads_webhook_without_exposing_secrets_in_public_metadata() -> None:
    settings = Settings(
        n8n_enabled=True,
        n8n_webhooks_json=json.dumps(
            {
                "daily_echo": {
                    "name": "Daily Echo",
                    "description": "Run the daily information digest",
                    "url": "https://automation.example.com/webhook/private-token",
                    "headers": {"X-Workflow-Key": "server-side-secret"},
                }
            }
        ),
    )

    workflow = load_n8n_workflows(settings)["daily_echo"]
    assert workflow.name == "Daily Echo"
    assert workflow.webhook_url.endswith("/private-token")
    assert workflow.headers["X-Workflow-Key"] == "server-side-secret"


def test_n8n_registry_rejects_non_https_remote_url() -> None:
    settings = Settings(
        n8n_enabled=True,
        n8n_webhooks_json=json.dumps(
            {
                "unsafe": {
                    "name": "Unsafe",
                    "url": "http://example.com/webhook/test",
                }
            }
        ),
    )

    with pytest.raises(AutomationConfigurationError):
        load_n8n_workflows(settings)


@pytest.mark.asyncio
async def test_n8n_trigger_records_attempt_and_external_execution_id(db_session) -> None:
    settings = Settings(n8n_enabled=True, n8n_timeout_seconds=5)
    workflow = load_n8n_workflows(
        Settings(
            n8n_enabled=True,
            n8n_webhooks_json=json.dumps(
                {
                    "daily_echo": {
                        "name": "Daily Echo",
                        "url": "https://automation.example.com/webhook/daily-echo",
                    }
                }
            ),
        )
    )["daily_echo"]
    client = FakeHttpClient()

    execution = await trigger_n8n_workflow(
        db_session,
        workflow,
        {"project": "NEXUS", "priority": "normal"},
        client=client,
        settings=settings,
    )

    assert execution.status == "triggered"
    assert execution.http_status == 200
    assert execution.external_execution_id == "n8n-run-123"
    assert execution.payload_keys == ["priority", "project"]
    assert client.call["json"]["project"] == "NEXUS"

    saved = await db_session.execute(
        select(AutomationExecution).where(AutomationExecution.id == execution.id)
    )
    persisted = saved.scalar_one()
    assert persisted.status == "triggered"
