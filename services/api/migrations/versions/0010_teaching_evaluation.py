"""Allow structured teaching references in evaluation records."""

import sqlalchemy as sa
from alembic import op

revision = "0010_teaching_evaluation"
down_revision = "0009_practice_kind"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("evaluation_items", "label", type_=sa.Text(), existing_type=sa.String(64))


def downgrade():
    op.alter_column("evaluation_items", "label", type_=sa.String(64), existing_type=sa.Text())
