"""One usage-data source per physical lift prevents double-counted journeys."""

from alembic import op
import sqlalchemy as sa

revision = "b63f0d220001"
down_revision = "a2b15acbaf42"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("devices", sa.Column("analytics_primary", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.execute(
        "UPDATE devices SET analytics_primary = false WHERE id NOT IN "
        "(SELECT id FROM (SELECT id, row_number() OVER (PARTITION BY asset_id ORDER BY created_at, id) AS rn "
        "FROM devices) ranked WHERE rn = 1)"
    )
    op.create_index(
        "uq_primary_device_per_asset",
        "devices",
        ["asset_id"],
        unique=True,
        postgresql_where=sa.text("analytics_primary = true"),
        sqlite_where=sa.text("analytics_primary = true"),
    )


def downgrade():
    op.drop_index("uq_primary_device_per_asset", table_name="devices")
    op.drop_column("devices", "analytics_primary")
