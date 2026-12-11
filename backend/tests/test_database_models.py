"""Tests for conversation persistence models using isolated SQLite."""

from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import selectinload

from app.database.base import Base
from app.database.models import Conversation, Message


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.mark.asyncio
async def test_conversation_and_messages_round_trip(db_session) -> None:
    started_at = datetime.now(timezone.utc)
    conversation = Conversation(title="NEXUS foundation")
    conversation.messages.extend(
        [
            Message(
                role="user",
                content="Create the backend foundation",
                created_at=started_at,
            ),
            Message(
                role="assistant",
                content="Starting with the API shell",
                created_at=started_at + timedelta(microseconds=1),
            ),
        ]
    )
    db_session.add(conversation)
    await db_session.commit()

    statement = (
        select(Conversation)
        .where(Conversation.id == conversation.id)
        .options(selectinload(Conversation.messages))
    )
    saved = (await db_session.execute(statement)).scalar_one()

    assert saved.title == "NEXUS foundation"
    assert [message.role for message in saved.messages] == ["user", "assistant"]
    assert saved.messages[0].content == "Create the backend foundation"


@pytest.mark.asyncio
async def test_deleting_conversation_deletes_its_messages(db_session) -> None:
    conversation = Conversation(title="Temporary")
    conversation.messages.append(Message(role="user", content="Temporary message"))
    db_session.add(conversation)
    await db_session.commit()

    await db_session.delete(conversation)
    await db_session.commit()

    remaining = await db_session.execute(select(Message))
    assert remaining.scalars().all() == []


@pytest.mark.asyncio
async def test_message_role_constraint_rejects_unknown_role(db_session) -> None:
    conversation = Conversation(title="Role validation")
    db_session.add(conversation)
    await db_session.flush()

    db_session.add(
        Message(
            conversation_id=conversation.id,
            role="not-a-role",
            content="This should be rejected",
        )
    )
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()
