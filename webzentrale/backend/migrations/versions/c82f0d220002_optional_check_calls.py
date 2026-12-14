"""Separate telemetry loggers from emergency devices with mandatory check calls."""
from alembic import op
import sqlalchemy as sa

revision = "c82f0d220002"
down_revision = "b63f0d220001"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("devices", sa.Column("check_calls_enabled", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.execute("UPDATE devices SET check_calls_enabled = false WHERE kind IN ('pico', 'logger') AND p100_id IS NULL AND sip_endpoint IS NULL")

def downgrade():
    op.drop_column("devices", "check_calls_enabled")
