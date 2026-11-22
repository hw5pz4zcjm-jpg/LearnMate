"""Store source text for teacher-provided documents."""

import sqlalchemy as sa
from alembic import op

revision = "0004_material_uploads"
down_revision = "0003_question_bank"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("materials", sa.Column("raw_content", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("materials", "raw_content")
