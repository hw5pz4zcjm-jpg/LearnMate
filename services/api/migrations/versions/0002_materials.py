"""Versioned course sources and line-based evidence."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002_materials"
down_revision = "0001_identity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "materials",
        sa.Column("id", sa.String(24), primary_key=True),
        sa.Column("topic", sa.String(24), nullable=False, index=True),
        sa.Column("locale", sa.String(2), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("source_path", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("revision", sa.String(40), nullable=False),
        sa.Column("license", sa.String(32), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
    )
    op.create_table(
        "chunks",
        sa.Column("id", sa.String(24), primary_key=True),
        sa.Column("material_id", sa.String(24), sa.ForeignKey("materials.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("heading", sa.Text(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("line_start", sa.Integer(), nullable=False),
        sa.Column("line_end", sa.Integer(), nullable=False),
        sa.Column("terms", postgresql.ARRAY(sa.Text()), nullable=False),
    )
    op.execute("ALTER TABLE chunks ADD COLUMN embedding vector(256) NOT NULL")
    op.execute("CREATE INDEX chunks_vector_idx ON chunks USING hnsw (embedding vector_cosine_ops)")


def downgrade() -> None:
    op.drop_table("chunks")
    op.drop_table("materials")
