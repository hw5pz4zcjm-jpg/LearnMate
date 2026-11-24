"""Preserve selected practice type while keeping legacy mixed sessions."""

import sqlalchemy as sa
from alembic import op

revision = "0009_practice_kind"
down_revision = "0008_question_reviews"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("learning_sessions", sa.Column("kind", sa.String(16), nullable=True))
    op.create_check_constraint("learning_session_kind", "learning_sessions",
                               "kind IS NULL OR kind IN ('mcq', 'short_answer')")


def downgrade():
    op.drop_constraint("learning_session_kind", "learning_sessions", type_="check")
    op.drop_column("learning_sessions", "kind")
