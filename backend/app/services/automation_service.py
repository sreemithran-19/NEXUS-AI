"""Safe registry and trigger service for configured n8n webhook automations."""

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.database.models import AutomationExecution

logger = logging.getLogger(__name__)


class AutomationConfigurationError(Exception):
    """Raised when a server-side automation configuration is invalid."""


@dataclass(frozen=True)
class N8nWorkflow:
    key: str
    name: str
    description: str
    webhook_url: str
    headers: dict[str, str]


def load_n8n_workflows(settings: Settings | None = None) -> dict[str, N8nWorkflow]:
    """Load the allow-listed workflow registry from backend environment settings."""
    configured = settings or get_settings()
    if not configured.n8n_enabled:
        return {}

    try:
        raw = json.loads(configured.n8n_webhooks_json or "{}")
    except json.JSONDecodeError as exc:
        raise AutomationConfigurationError("N8N_WEBHOOKS_JSON must contain valid JSON.") from exc

    if not isinstance(raw, dict):
        raise AutomationConfigurationError("N8N_WEBHOOKS_JSON must be a JSON object.")

    workflows: dict[str, N8nWorkflow] = {}
    for key, item in raw.items():
        if (
            not isinstance(key, str)
            or not key
            or len(key) > 80
            or not all(char.isalnum() or char in "_-" for char in key)
        ):
            raise AutomationConfigurationError("An n8n workflow key is invalid.")
        if not isinstance(item, dict):
            raise AutomationConfigurationError(f"Workflow '{key}' must be a JSON object.")

        name = item.get("name")
        description = item.get("description", "")
        url = item.get("url")
        headers = item.get("headers", {})
        if not isinstance(name, str) or not name.strip():
            raise AutomationConfigurationError(f"Workflow '{key}' needs a name.")
        if not isinstance(description, str):
            raise AutomationConfigurationError(f"Workflow '{key}' description must be text.")
        if not isinstance(url, str):
            raise AutomationConfigurationError(f"Workflow '{key}' needs a webhook URL.")
        parsed = urlparse(url)
        local_http = parsed.scheme == "http" and parsed.hostname in {
            "localhost",
            "127.0.0.1",
            "::1",
        }
        if parsed.scheme != "https" and not local_http:
            raise AutomationConfigurationError(
                f"Workflow '{key}' must use HTTPS, except for a localhost development URL."
            )
        if not parsed.netloc or parsed.username or parsed.password:
            raise AutomationConfigurationError(f"Workflow '{key}' webhook URL is invalid.")
        if not isinstance(headers, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in headers.items()
        ):
            raise AutomationConfigurationError(f"Workflow '{key}' headers must be text pairs.")

        workflows[key] = N8nWorkflow(
            key=key,
            name=name.strip()[:160],
            description=description.strip()[:500],
            webhook_url=url,
            headers=headers,
        )
    return workflows


async def list_automation_executions(
    session: AsyncSession, limit: int = 50, offset: int = 0
) -> list[AutomationExecution]:
    statement = (
        select(AutomationExecution)
        .order_by(AutomationExecution.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await session.execute(statement)
    return list(result.scalars().all())


def _external_execution_id(response: httpx.Response) -> str | None:
    try:
        body = response.json()
    except ValueError:
        return None
    if not isinstance(body, dict):
        return None
    value = body.get("executionId") or body.get("execution_id")
    return str(value)[:128] if value is not None else None


async def trigger_n8n_workflow(
    session: AsyncSession,
    workflow: N8nWorkflow,
    payload: dict[str, Any],
    client: Any | None = None,
    settings: Settings | None = None,
) -> AutomationExecution:
    """Record an explicit workflow trigger, then call its allow-listed webhook."""
    configured = settings or get_settings()
    execution = AutomationExecution(
        workflow_key=workflow.key,
        workflow_name=workflow.name,
        status="triggering",
        payload_keys=sorted(str(key)[:80] for key in payload.keys())[:50],
    )
    session.add(execution)
    await session.commit()
    await session.refresh(execution)

    try:
        if client is not None:
            response = await client.post(
                workflow.webhook_url,
                json=payload,
                headers=workflow.headers,
                timeout=configured.n8n_timeout_seconds,
            )
            response.raise_for_status()
        else:
            async with httpx.AsyncClient(timeout=configured.n8n_timeout_seconds) as http_client:
                response = await http_client.post(
                    workflow.webhook_url,
                    json=payload,
                    headers=workflow.headers,
                )
                response.raise_for_status()

        execution.status = "triggered"
        execution.http_status = response.status_code
        execution.external_execution_id = _external_execution_id(response)
        execution.error_message = None
    except httpx.HTTPStatusError as exc:
        execution.status = "failed"
        execution.http_status = exc.response.status_code
        execution.error_message = (
            f"n8n rejected the webhook request (HTTP {exc.response.status_code})."
        )
    except Exception:
        execution.status = "failed"
        execution.error_message = (
            "Could not reach the configured n8n webhook. Check the URL, authentication, and network."
        )
        logger.exception("n8n webhook trigger failed for workflow key %s", workflow.key)

    execution.finished_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(execution)
    return execution
