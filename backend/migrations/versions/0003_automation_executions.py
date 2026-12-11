"""Add n8n automation execution audit records.

Revision ID: 0003_automation_executions
Revises: 0002_message_citations
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_automation_executions"
down_revision: Union[str, None] = "0002_message_citations"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "automation_executions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workflow_key", sa.String(length=80), nullable=False),
        sa.Column("workflow_name", sa.String(length=160), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("payload_keys", sa.JSON(), server_default=sa.text("'[]'"), nullable=False),
        sa.Column("external_execution_id", sa.String(length=128), nullable=True),
        sa.Column("http_status", sa.Integer(), nullable=True),
        sa.Column("error_message", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('triggering', 'triggered', 'failed')",
            name="ck_automation_executions_status",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_automation_executions_workflow_key",
        "automation_executions",
        ["workflow_key"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_automation_executions_workflow_key",
        table_name="automation_executions",
    )
    op.drop_table("automation_executions")
