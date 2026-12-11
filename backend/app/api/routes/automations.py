"""n8n webhook automation endpoints."""

import json
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database.connection import get_db_session
from app.database.models import AutomationExecution
from app.schemas.automations import (
    AutomationExecutionRead,
    AutomationTriggerRequest,
    AutomationWorkflowRead,
)
from app.services.automation_service import (
    AutomationConfigurationError,
    list_automation_executions,
    load_n8n_workflows,
    trigger_n8n_workflow,
)

router = APIRouter(prefix="/automations", tags=["automations"])


@router.get("", response_model=list[AutomationWorkflowRead], summary="List configured automations")
async def list_automations_endpoint() -> list[AutomationWorkflowRead]:
    try:
        workflows = load_n8n_workflows()
    except AutomationConfigurationError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return [
        AutomationWorkflowRead(
            key=workflow.key,
            name=workflow.name,
            description=workflow.description,
        )
        for workflow in workflows.values()
    ]


@router.post(
    "/{workflow_key}/trigger",
    response_model=AutomationExecutionRead,
    summary="Trigger a registered n8n workflow",
)
async def trigger_automation_endpoint(
    workflow_key: str,
    request: AutomationTriggerRequest,
    session: AsyncSession = Depends(get_db_session),
) -> AutomationExecutionRead:
    try:
        workflows = load_n8n_workflows()
    except AutomationConfigurationError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    workflow = workflows.get(workflow_key)
    if workflow is None:
        raise HTTPException(
            status_code=404,
            detail="This workflow is not registered in NEXUS. Configure it in backend/.env first.",
        )

    payload_size = len(json.dumps(request.payload, ensure_ascii=False).encode("utf-8"))
    if payload_size > 65536:
        raise HTTPException(status_code=413, detail="Automation payload exceeds 64 KB.")

    execution = await trigger_n8n_workflow(session, workflow, request.payload)
    return execution


@router.get(
    "/executions",
    response_model=list[AutomationExecutionRead],
    summary="List recent automation trigger records",
)
async def list_automation_executions_endpoint(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db_session),
) -> list[AutomationExecutionRead]:
    return await list_automation_executions(session, limit=limit, offset=offset)


@router.get(
    "/executions/{execution_id}",
    response_model=AutomationExecutionRead,
    summary="Get one automation trigger record",
)
async def get_automation_execution_endpoint(
    execution_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> AutomationExecutionRead:
    result = await session.execute(
        select(AutomationExecution).where(AutomationExecution.id == execution_id)
    )
    execution = result.scalar_one_or_none()
    if execution is None:
        raise HTTPException(status_code=404, detail="Automation execution not found.")
    return execution
