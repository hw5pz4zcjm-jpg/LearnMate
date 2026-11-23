"""Persist student practice, submissions and workflow traces."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0006_learning"
down_revision = "0005_bank_publication_order"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "learning_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("topic", sa.String(24), nullable=False),
        sa.Column("bank_version", sa.String(40), nullable=False),
        sa.Column("locale", sa.String(2), nullable=False),
        sa.Column("question_id", sa.String(40), nullable=True),
        sa.Column("hints", sa.Integer(), server_default="0", nullable=False),
        sa.Column("wrong_streak", sa.Integer(), server_default="0", nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("id", "user_id", name="uq_learning_session_owner"),
    )
    op.create_index("ix_learning_sessions_user", "learning_sessions", ["user_id", "updated_at"])
    op.create_table(
        "attempts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.String(40), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("idempotency_key", sa.Uuid(), nullable=False),
        sa.Column("result", JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["session_id", "user_id"], ["learning_sessions.id", "learning_sessions.user_id"],
                                ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "idempotency_key", name="uq_attempt_idempotency"),
    )
    op.create_index("ix_attempts_student", "attempts", ["user_id", "created_at"])
    op.create_index("ix_attempts_session", "attempts", ["session_id"])
    op.create_table(
        "agent_runs",
        sa.Column("attempt_id", sa.Uuid(), sa.ForeignKey("attempts.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("mode", sa.String(8), nullable=False),
        sa.Column("steps", JSONB, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("agent_runs")
    op.drop_table("attempts")
    op.drop_table("learning_sessions")
