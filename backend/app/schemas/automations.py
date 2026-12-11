"""Schemas for configured n8n workflows and their trigger audit records."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AutomationWorkflowRead(BaseModel):
    key: str
    name: str
    description: str


class AutomationTriggerRequest(BaseModel):
    confirm: Literal[True]
    payload: dict[str, Any] = Field(default_factory=dict)


class AutomationExecutionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workflow_key: str
    workflow_name: str
    status: Literal["triggering", "triggered", "failed"]
    payload_keys: list[str]
    external_execution_id: str | None = None
    http_status: int | None = None
    error_message: str | None = None
    created_at: datetime
    finished_at: datetime | None = None
