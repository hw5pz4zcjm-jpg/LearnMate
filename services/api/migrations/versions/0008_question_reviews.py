"""Keep human review decisions with the exact draft revision."""

import sqlalchemy as sa
from alembic import op

revision = "0008_question_reviews"
down_revision = "0007_evaluations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "question_reviews",
        sa.Column("version", sa.String(40), primary_key=True),
        sa.Column("question_id", sa.String(40), primary_key=True),
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column("reviewer_key", sa.String(240), primary_key=True),
        sa.Column("reviewer", sa.String(80), nullable=False),
        sa.Column("decision", sa.String(16), nullable=False),
        sa.Column("note", sa.String(500), nullable=False),
        sa.Column("reviewed_on", sa.Date(), nullable=False),
        sa.CheckConstraint("decision IN ('approved', 'needs_changes')", name="question_review_decision"),
    )


def downgrade() -> None:
    op.drop_table("question_reviews")
