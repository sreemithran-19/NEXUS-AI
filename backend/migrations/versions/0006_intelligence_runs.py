"""Persist inspectable intelligence run plans and outcomes."""
from alembic import op
import sqlalchemy as sa

revision = "0006_intelligence_runs"
down_revision = "0005_memory_embeddings"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "intelligence_runs",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("conversation_id", sa.Uuid(), sa.ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_type", sa.String(length=24), nullable=False),
        sa.Column("complexity", sa.String(length=16), nullable=False),
        sa.Column("risk_level", sa.String(length=16), nullable=False),
        sa.Column("route", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("plan", sa.JSON(), nullable=False),
        sa.Column("outcome_summary", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('running', 'completed', 'failed')", name="ck_intelligence_runs_status"),
    )
    op.create_index("ix_intelligence_runs_conversation_id", "intelligence_runs", ["conversation_id"])
    op.create_index("ix_intelligence_runs_created_at", "intelligence_runs", ["created_at"])

def downgrade() -> None:
    op.drop_index("ix_intelligence_runs_created_at", table_name="intelligence_runs")
    op.drop_index("ix_intelligence_runs_conversation_id", table_name="intelligence_runs")
    op.drop_table("intelligence_runs")
