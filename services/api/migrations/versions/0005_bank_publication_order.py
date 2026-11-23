"""Order frozen question banks by publication, independently of version labels."""

import sqlalchemy as sa
from alembic import op

revision = "0005_bank_publication_order"
down_revision = "0004_material_uploads"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "question_banks",
        sa.Column("publication_order", sa.BigInteger(), sa.Identity(), nullable=False),
    )
    # Existing releases have no recorded publish time. Preserve their previous visible order.
    op.execute("""
        WITH legacy AS (
            SELECT version, -row_number() OVER (ORDER BY version DESC) AS position
            FROM question_banks
        )
        UPDATE question_banks AS bank SET publication_order = legacy.position
        FROM legacy WHERE bank.version = legacy.version
    """)
    op.create_unique_constraint(
        "uq_question_banks_publication_order", "question_banks", ["publication_order"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_question_banks_publication_order", "question_banks", type_="unique")
    op.drop_column("question_banks", "publication_order")
