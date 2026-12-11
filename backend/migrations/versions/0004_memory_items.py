"""Add user-managed long-term memory records.

Revision ID: 0004_memory_items
Revises: 0003_automation_executions
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_memory_items"
down_revision: Union[str, None] = "0003_automation_executions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "memory_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="tentative", nullable=False),
        sa.Column("confidence", sa.Float(), server_default="0.75", nullable=False),
        sa.Column("project_key", sa.String(length=100), nullable=True),
        sa.Column("source_type", sa.String(length=16), server_default="manual", nullable=False),
        sa.Column("source_label", sa.String(length=200), nullable=True),
        sa.Column("source_conversation_id", sa.Uuid(), nullable=True),
        sa.Column("source_message_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "category IN ('profile', 'preference', 'project_fact', 'decision', 'learning_note', 'workflow', 'general')",
            name="ck_memory_items_category",
        ),
        sa.CheckConstraint(
            "status IN ('confirmed', 'tentative', 'archived')",
            name="ck_memory_items_status",
        ),
        sa.CheckConstraint(
            "source_type IN ('manual', 'conversation')",
            name="ck_memory_items_source_type",
        ),
        sa.CheckConstraint(
            "confidence >= 0.0 AND confidence <= 1.0",
            name="ck_memory_items_confidence",
        ),
        sa.ForeignKeyConstraint(
            ["source_conversation_id"],
            ["conversations.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_message_id"],
            ["messages.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_memory_items_category", "memory_items", ["category"], unique=False)
    op.create_index("ix_memory_items_status", "memory_items", ["status"], unique=False)
    op.create_index("ix_memory_items_project_key", "memory_items", ["project_key"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_memory_items_project_key", table_name="memory_items")
    op.drop_index("ix_memory_items_status", table_name="memory_items")
    op.drop_index("ix_memory_items_category", table_name="memory_items")
    op.drop_table("memory_items")
