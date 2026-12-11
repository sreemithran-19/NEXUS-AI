"""Conversation and message orchestration with bounded model context."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import Conversation, Message
from app.providers.base import ChatInput, ModelProvider, ModelReply
from app.services.memory_service import format_memory_context, retrieve_relevant_memories

MAX_CONTEXT_MESSAGES = 20


async def create_conversation(session: AsyncSession, title: str) -> Conversation:
    conversation = Conversation(title=title)
    session.add(conversation)
    await session.commit()
    await session.refresh(conversation)
    return conversation


async def list_conversations(
    session: AsyncSession, limit: int = 50, offset: int = 0
) -> list[Conversation]:
    statement = (
        select(Conversation)
        .order_by(Conversation.updated_at.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await session.execute(statement)
    return list(result.scalars().all())


async def get_conversation(
    session: AsyncSession, conversation_id: UUID
) -> Conversation | None:
    statement = (
        select(Conversation)
        .where(Conversation.id == conversation_id)
        .options(selectinload(Conversation.messages))
    )
    result = await session.execute(statement)
    return result.scalar_one_or_none()


async def send_message(
    session: AsyncSession,
    conversation_id: UUID,
    content: str,
    provider: ModelProvider,
) -> tuple[Message, Message, ModelReply] | None:
    conversation = await get_conversation(session, conversation_id)
    if conversation is None:
        return None

    user_message = Message(
        role="user",
        content=content,
        created_at=datetime.now(timezone.utc),
    )
    conversation.messages.append(user_message)
    conversation.updated_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(user_message)

    history = conversation.messages[-MAX_CONTEXT_MESSAGES:]
    model_messages = [
        ChatInput(role=item.role, content=item.content)
        for item in history
        if item.role in {"system", "user", "assistant"}
    ]

    relevant_memories = await retrieve_relevant_memories(session, content)
    memory_context = format_memory_context(relevant_memories)
    if memory_context:
        model_messages.insert(0, ChatInput(role="system", content=memory_context))

    # The user's message is committed before the model call. A provider failure
    # leaves that message visible, but never creates a fabricated assistant reply.
    reply = await provider.generate(model_messages)

    assistant_message = Message(
        role="assistant",
        content=reply.text,
        citations=reply.citations,
        created_at=datetime.now(timezone.utc),
    )
    conversation.messages.append(assistant_message)
    conversation.updated_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(assistant_message)

    return user_message, assistant_message, reply
