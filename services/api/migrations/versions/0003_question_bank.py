"""Frozen reviewed question banks."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0003_question_bank"
down_revision = "0002_materials"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "question_banks",
        sa.Column("version", sa.String(40), primary_key=True),
        sa.Column("sha256", sa.String(64), nullable=False),
    )
    op.create_table(
        "questions",
        sa.Column("version", sa.String(40), sa.ForeignKey("question_banks.version"), primary_key=True),
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("topic", sa.String(24), nullable=False, index=True),
        sa.Column("evidence_id", sa.String(24), sa.ForeignKey("chunks.id"), nullable=False),
        sa.Column("payload", JSONB, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("questions")
    op.drop_table("question_banks")
