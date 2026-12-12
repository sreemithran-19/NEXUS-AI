"""Add pgvector embeddings for semantic memory retrieval.

Revision ID: 0005_memory_embeddings
Revises: 0004_memory_items
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision: str = "0005_memory_embeddings"
down_revision: Union[str, None] = "0004_memory_items"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.add_column(
        "memory_items",
        sa.Column("embedding", Vector(1536), nullable=True),
    )
    op.execute(
        "CREATE INDEX ix_memory_items_embedding_hnsw "
        "ON memory_items USING hnsw (embedding vector_cosine_ops) "
        "WHERE embedding IS NOT NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_memory_items_embedding_hnsw")
    op.drop_column("memory_items", "embedding")
