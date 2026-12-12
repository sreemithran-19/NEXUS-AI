"""Inspectable long-term memory endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database.connection import get_db_session
from app.schemas.memory import (
    MemoryCreate,
    MemoryFromMessageCreate,
    MemoryRead,
    MemoryReindexRead,
    MemoryUpdate,
)
from app.services.memory_service import (
    create_memory,
    create_memory_from_message,
    delete_memory,
    get_memory,
    list_memories,
    reindex_missing_memory_embeddings,
    update_memory,
)

router = APIRouter(prefix="/memories", tags=["memory"])


@router.post(
    "",
    response_model=MemoryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a memory record",
)
async def create_memory_endpoint(
    payload: MemoryCreate,
    session: AsyncSession = Depends(get_db_session),
) -> MemoryRead:
    return await create_memory(session, payload)


@router.post(
    "/from-message/{message_id}",
    response_model=MemoryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Save a conversation message to memory",
)
async def create_memory_from_message_endpoint(
    message_id: UUID,
    payload: MemoryFromMessageCreate,
    session: AsyncSession = Depends(get_db_session),
) -> MemoryRead:
    memory = await create_memory_from_message(session, message_id, payload)
    if memory is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation message was not found or cannot be saved as memory.",
        )
    return memory


@router.post(
    "/reindex",
    response_model=MemoryReindexRead,
    summary="Generate embeddings for older memory records",
)
async def reindex_memories_endpoint(
    limit: int = Query(default=25, ge=1, le=100),
    session: AsyncSession = Depends(get_db_session),
) -> MemoryReindexRead:
    settings = get_settings()
    if not settings.memory_embeddings_enabled:
        raise HTTPException(
            status_code=409,
            detail="Enable MEMORY_EMBEDDINGS_ENABLED in backend/.env to index memories.",
        )
    if not settings.openai_api_key:
        raise HTTPException(
            status_code=409,
            detail="Configure OPENAI_API_KEY in backend/.env to index memories.",
        )
    if session.get_bind().dialect.name != "postgresql":
        raise HTTPException(
            status_code=409,
            detail="Semantic memory indexing requires the PostgreSQL pgvector database.",
        )
    return await reindex_missing_memory_embeddings(session, limit=limit)


@router.get("", response_model=list[MemoryRead], summary="List and search memories")
async def list_memories_endpoint(
    q: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    project_key: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db_session),
) -> list[MemoryRead]:
    allowed_categories = {
        "profile", "preference", "project_fact", "decision",
        "learning_note", "workflow", "general",
    }
    allowed_statuses = {"confirmed", "tentative", "archived"}
    if category is not None and category not in allowed_categories:
        raise HTTPException(status_code=422, detail="Unknown memory category.")
    if status_filter is not None and status_filter not in allowed_statuses:
        raise HTTPException(status_code=422, detail="Unknown memory status.")

    return await list_memories(
        session,
        query=q,
        category=category,
        status=status_filter,
        project_key=project_key,
        limit=limit,
        offset=offset,
    )


@router.get("/{memory_id}", response_model=MemoryRead, summary="Read one memory")
async def get_memory_endpoint(
    memory_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> MemoryRead:
    memory = await get_memory(session, memory_id)
    if memory is None:
        raise HTTPException(status_code=404, detail="Memory not found.")
    return memory


@router.patch("/{memory_id}", response_model=MemoryRead, summary="Edit a memory")
async def update_memory_endpoint(
    memory_id: UUID,
    payload: MemoryUpdate,
    session: AsyncSession = Depends(get_db_session),
) -> MemoryRead:
    memory = await get_memory(session, memory_id)
    if memory is None:
        raise HTTPException(status_code=404, detail="Memory not found.")
    return await update_memory(session, memory, payload)


@router.delete(
    "/{memory_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a memory permanently",
)
async def delete_memory_endpoint(
    memory_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> Response:
    memory = await get_memory(session, memory_id)
    if memory is None:
        raise HTTPException(status_code=404, detail="Memory not found.")
    await delete_memory(session, memory)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
