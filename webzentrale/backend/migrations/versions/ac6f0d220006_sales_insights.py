"""Copyright (c) 2026 Jörg Harzmann. Quality evidence, sales workflow and frozen customer reports."""
from alembic import op
import sqlalchemy as sa

revision = "ac6f0d220006"
down_revision = "fb5f0d220005"
branch_labels = None
depends_on = None


def upgrade():
    for name, kind in [("counter_seconds", sa.Float()), ("counter_invalid", sa.Integer()), ("fault_episodes", sa.Integer())]:
        op.add_column("aggregates", sa.Column(name, kind, nullable=True))
    op.create_index("ix_aggregate_quality_backfill", "aggregates", ["bucket"], postgresql_where=sa.text("counter_invalid IS NULL"), sqlite_where=sa.text("counter_invalid IS NULL"))
    op.create_table(
        "sales_opportunities",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("asset_id", sa.String(36), sa.ForeignKey("assets.id"), nullable=False, index=True),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("owner", sa.String(200), nullable=False),
        sa.Column("next_step", sa.Text(), nullable=False),
        sa.Column("follow_up", sa.String(10), nullable=True),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("asset_id", "kind"),
    )
    op.create_table(
        "customer_reports",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("customer_id", sa.String(36), sa.ForeignKey("customers.id"), nullable=False, index=True),
        sa.Column("author", sa.String(200), nullable=False),
        sa.Column("language", sa.String(2), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("pdf", sa.LargeBinary(), nullable=False),
        sa.Column("csv", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("customer_reports")
    op.drop_table("sales_opportunities")
    op.drop_index("ix_aggregate_quality_backfill", table_name="aggregates")
    for name in ["fault_episodes", "counter_invalid", "counter_seconds"]:
        op.drop_column("aggregates", name)
