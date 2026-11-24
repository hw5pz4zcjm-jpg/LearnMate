"""Store source-traceable public practice separately from locally reviewed banks."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0012_public_course_bank"
down_revision = "0011_practice_review"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("public_question_banks",
        sa.Column("version", sa.String(40), primary_key=True),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("payload", JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("public_question_banks")
