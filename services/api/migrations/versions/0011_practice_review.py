"""Persist bounded targeted practice plans without changing existing sessions."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0011_practice_review"
down_revision = "0010_teaching_evaluation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("learning_sessions", sa.Column("question_ids", JSONB, nullable=True))
    op.add_column("learning_sessions", sa.Column(
        "source_session_id", sa.Uuid(),
        sa.ForeignKey("learning_sessions.id", ondelete="SET NULL"), nullable=True,
    ))
    op.create_index("ix_learning_sessions_source", "learning_sessions", ["source_session_id"])


def downgrade() -> None:
    op.drop_index("ix_learning_sessions_source", table_name="learning_sessions")
    op.drop_column("learning_sessions", "source_session_id")
    op.drop_column("learning_sessions", "question_ids")
