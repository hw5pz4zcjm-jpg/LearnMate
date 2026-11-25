"""Persist teacher guidance without changing learner records."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0016_teacher_insights"
down_revision = "0015_personalized_learning"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("teacher_insights",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("teacher_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("teacher_id", "student_id", "fingerprint", name="uq_teacher_insight_input"),
    )
    op.create_index("ix_teacher_insight_student", "teacher_insights", ["teacher_id", "student_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_teacher_insight_student", table_name="teacher_insights")
    op.drop_table("teacher_insights")
