"""Persistent conversation and multi-provider chat endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database.connection import get_db_session
from app.database.models import IntelligenceRun
from app.providers.base import ModelProvider, ProviderConfigurationError, ProviderError
from app.providers.dependencies import get_provider_registry, get_provider_status
from app.schemas.chat import (
    ConversationCreate,
    ConversationDetail,
    ConversationRead,
    MessageCreate,
    ProviderStatus,
    SendMessageResponse,
)
from app.services.chat_service import (
    create_conversation,
    get_conversation,
    list_conversations,
    send_message,
)

router = APIRouter(tags=["chat"])


@router.get("/providers", response_model=list[ProviderStatus], summary="List AI providers")
async def list_providers_endpoint() -> list[dict[str, object]]:
    """Return available provider names and configuration status only."""
    return get_provider_status()


@router.post(
    "/conversations",
    response_model=ConversationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a conversation",
)
async def create_conversation_endpoint(
    payload: ConversationCreate,
    session: AsyncSession = Depends(get_db_session),
) -> ConversationRead:
    return await create_conversation(session, payload.title)


@router.get(
    "/conversations",
    response_model=list[ConversationRead],
    summary="List conversations",
)
async def list_conversations_endpoint(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db_session),
) -> list[ConversationRead]:
    return await list_conversations(session, limit=limit, offset=offset)


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationDetail,
    summary="Get a conversation with its messages",
)
async def get_conversation_endpoint(
    conversation_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> ConversationDetail:
    conversation = await get_conversation(session, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conversation


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=SendMessageResponse,
    summary="Send a message with the selected AI provider",
)
async def send_message_endpoint(
    conversation_id: UUID,
    payload: MessageCreate,
    session: AsyncSession = Depends(get_db_session),
    registry: dict[str, ModelProvider] = Depends(get_provider_registry),
) -> SendMessageResponse:
    provider_name = payload.provider or get_settings().default_provider
    provider = registry.get(provider_name)
    if provider is None:
        raise HTTPException(status_code=400, detail="The selected AI provider is not available.")

    try:
        result = await send_message(session, conversation_id, payload.content, provider)
    except ProviderConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(
            status_code=502,
            detail=(
                "Your message was saved, but the model did not return a response. "
                "Check provider settings, then send a new message."
            ),
        ) from exc

    if result is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    user_message, assistant_message, reply, intelligence_plan, intelligence_run_id = result
    return SendMessageResponse(
        conversation_id=conversation_id,
        user_message=user_message,
        assistant_message=assistant_message,
        provider=provider_name,
        model=reply.model,
        input_tokens=reply.input_tokens,
        output_tokens=reply.output_tokens,
        citations=reply.citations,
        intelligence_plan=intelligence_plan.to_dict(),
        intelligence_run_id=intelligence_run_id,
    )


@router.get(
    "/conversations/{conversation_id}/intelligence-runs",
    summary="List inspectable intelligence runs for a conversation",
)
async def list_intelligence_runs_endpoint(
    conversation_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> list[dict[str, object]]:
    conversation = await get_conversation(session, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    result = await session.execute(
        select(IntelligenceRun)
        .where(IntelligenceRun.conversation_id == conversation_id)
        .order_by(IntelligenceRun.created_at.desc())
        .limit(50)
    )
    runs = result.scalars().all()
    return [
        {
            "run_id": str(run.id),
            "request_type": run.request_type,
            "complexity": run.complexity,
            "risk_level": run.risk_level,
            "route": run.route,
            "status": run.status,
            "plan": run.plan,
            "outcome_summary": run.outcome_summary,
            "created_at": run.created_at.isoformat(),
            "finished_at": run.finished_at.isoformat() if run.finished_at else None,
        }
        for run in runs
    ]
