"""Versioned curricula, per-student reading and module-scoped practice."""

import sqlalchemy as sa
from alembic import op

revision = "0013_modular_learning"
down_revision = "0012_public_course_bank"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("curriculum_versions",
        sa.Column("version", sa.String(40), primary_key=True),
        sa.Column("sha256", sa.String(64), nullable=False),
    )
    op.create_table("module_readings",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("curriculum_version", sa.String(40), primary_key=True),
        sa.Column("module_id", sa.String(40), primary_key=True),
        sa.Column("read_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.add_column("learning_sessions", sa.Column("module_id", sa.String(40), nullable=True))
    op.add_column("learning_sessions", sa.Column("curriculum_version", sa.String(40), nullable=True))
    op.create_index("ix_learning_sessions_module", "learning_sessions", ["user_id", "curriculum_version", "module_id"])


def downgrade() -> None:
    op.drop_index("ix_learning_sessions_module", table_name="learning_sessions")
    op.drop_column("learning_sessions", "curriculum_version")
    op.drop_column("learning_sessions", "module_id")
    op.drop_table("module_readings")
    op.drop_table("curriculum_versions")
