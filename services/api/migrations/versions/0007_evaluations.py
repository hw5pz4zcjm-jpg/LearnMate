"""Public evaluation data, split-separated examples and experiment traces."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0007_evaluations"
down_revision = "0006_learning"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "evaluation_datasets",
        sa.Column("version", sa.String(40), primary_key=True),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("metadata", JSONB, nullable=False),
    )
    op.create_table(
        "evaluation_items",
        sa.Column("version", sa.String(40), sa.ForeignKey("evaluation_datasets.version"), primary_key=True),
        sa.Column("split", sa.String(5), primary_key=True),
        sa.Column("number", sa.Integer(), primary_key=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("normalized", sa.Text(), nullable=False),
        sa.Column("label", sa.String(64), nullable=False),
        sa.CheckConstraint("split IN ('train', 'test')", name="evaluation_item_split"),
    )
    op.create_index("ix_eval_lookup", "evaluation_items", ["version", "split", "label"])
    op.create_index("ix_eval_dedup", "evaluation_items", ["version", "split", "normalized"])
    op.execute("""
        CREATE INDEX ix_eval_train_terms ON evaluation_items
        USING gin (to_tsvector('simple', body)) WHERE split = 'train'
    """)
    op.create_table(
        "experiment_runs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("teacher_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.String(40), sa.ForeignKey("evaluation_datasets.version"), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("settings", JSONB, nullable=False),
        sa.Column("sample_ids", JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
    )
    op.execute("""
        CREATE UNIQUE INDEX ix_one_active_experiment ON experiment_runs ((true))
        WHERE status IN ('queued', 'running')
    """)
    op.create_table(
        "experiment_predictions",
        sa.Column("run_id", sa.Uuid(), sa.ForeignKey("experiment_runs.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("variant", sa.String(1), primary_key=True),
        sa.Column("item_number", sa.Integer(), primary_key=True),
        sa.Column("record", JSONB, nullable=False),
    )


def downgrade():
    op.drop_table("experiment_predictions")
    op.drop_table("experiment_runs")
    op.drop_table("evaluation_items")
    op.drop_table("evaluation_datasets")
