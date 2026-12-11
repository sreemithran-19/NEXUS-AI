"""Persistent conversation and chat endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db_session
from app.providers.base import ProviderConfigurationError, ProviderError
from app.providers.dependencies import get_model_provider
from app.providers.base import ModelProvider
from app.schemas.chat import (
    ConversationCreate,
    ConversationDetail,
    ConversationRead,
    MessageCreate,
    SendMessageResponse,
)
from app.services.chat_service import (
    create_conversation,
    get_conversation,
    list_conversations,
    send_message,
)

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post(
    "",
    response_model=ConversationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a conversation",
)
async def create_conversation_endpoint(
    payload: ConversationCreate,
    session: AsyncSession = Depends(get_db_session),
) -> ConversationRead:
    return await create_conversation(session, payload.title)


@router.get("", response_model=list[ConversationRead], summary="List conversations")
async def list_conversations_endpoint(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db_session),
) -> list[ConversationRead]:
    return await list_conversations(session, limit=limit, offset=offset)


@router.get(
    "/{conversation_id}",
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
    "/{conversation_id}/messages",
    response_model=SendMessageResponse,
    summary="Send a message and generate an assistant reply",
)
async def send_message_endpoint(
    conversation_id: UUID,
    payload: MessageCreate,
    session: AsyncSession = Depends(get_db_session),
    provider: ModelProvider = Depends(get_model_provider),
) -> SendMessageResponse:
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

    user_message, assistant_message, reply = result
    return SendMessageResponse(
        conversation_id=conversation_id,
        user_message=user_message,
        assistant_message=assistant_message,
        model=reply.model,
        input_tokens=reply.input_tokens,
        output_tokens=reply.output_tokens,
    )
