"""Per-student knowledge evidence and persistent teaching plans."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0015_personalized_learning"
down_revision = "0014_open_bank"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("knowledge_states",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("skill", sa.String(40), primary_key=True),
        sa.Column("mastery", sa.Float(), nullable=False),
        sa.Column("practice_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("independent_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("independent_correct", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("assisted_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("repeat_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table("knowledge_observations",
        sa.Column("attempt_id", sa.Uuid(), sa.ForeignKey("attempts.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill", sa.String(40), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("independent", sa.Boolean(), nullable=False),
        sa.Column("reason", sa.String(24), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_knowledge_user_stem", "knowledge_observations", ["user_id", "fingerprint"])
    op.create_table("learner_preferences",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
    )
    op.create_table("learning_plans",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_session_id", sa.Uuid(), sa.ForeignKey("learning_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.String(40), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "fingerprint", name="uq_learning_plan_input"),
    )
    op.add_column("learning_sessions", sa.Column("learning_plan_id", sa.Uuid(),
        sa.ForeignKey("learning_plans.id", ondelete="SET NULL"), nullable=True))
    op.create_index("ix_session_learning_plan", "learning_sessions", ["learning_plan_id"], unique=True,
                    postgresql_where=sa.text("learning_plan_id IS NOT NULL"))


def downgrade() -> None:
    op.drop_index("ix_session_learning_plan", table_name="learning_sessions")
    op.drop_column("learning_sessions", "learning_plan_id")
    op.drop_table("learning_plans")
    op.drop_table("learner_preferences")
    op.drop_index("ix_knowledge_user_stem", table_name="knowledge_observations")
    op.drop_table("knowledge_observations")
    op.drop_table("knowledge_states")
