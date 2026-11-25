"""Mixed-license knowledge bank and bounded remediation context."""

import sqlalchemy as sa
from alembic import op

revision = "0014_open_bank"
down_revision = "0013_modular_learning"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("open_question_banks",
        sa.Column("version", sa.String(40), primary_key=True),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("payload", sa.dialects.postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.add_column("learning_sessions", sa.Column("open_skill", sa.String(40), nullable=True))
    op.add_column("learning_sessions", sa.Column("remediation_origin_question", sa.String(40), nullable=True))
    op.create_index("ix_session_remediation_active", "learning_sessions",
        ["user_id", "source_session_id", "remediation_origin_question"], unique=True,
        postgresql_where=sa.text("question_id IS NOT NULL AND remediation_origin_question IS NOT NULL"))


def downgrade() -> None:
    op.drop_index("ix_session_remediation_active", table_name="learning_sessions")
    op.drop_column("learning_sessions", "remediation_origin_question")
    op.drop_column("learning_sessions", "open_skill")
    op.drop_table("open_question_banks")
