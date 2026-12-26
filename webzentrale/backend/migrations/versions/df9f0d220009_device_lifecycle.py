"""Copyright (c) 2026 Jörg Harzmann. Administrative device lifecycle without modifying operational columns or history."""
from alembic import op
import sqlalchemy as sa

revision="df9f0d220009"
down_revision="ce8f0d220008"
branch_labels=None
depends_on=None


def upgrade():
    for column in [sa.Column("manufacturer",sa.String(160),nullable=False,server_default=""),
        sa.Column("model",sa.String(160),nullable=False,server_default=""),
        sa.Column("serial_number",sa.String(160),nullable=False,server_default=""),
        sa.Column("installation_location",sa.String(500),nullable=False,server_default=""),
        sa.Column("notes",sa.Text(),nullable=False,server_default=""),
        sa.Column("revision",sa.Integer(),nullable=False,server_default="1"),
        sa.Column("updated_at",sa.DateTime(timezone=True),nullable=True),
        sa.Column("archived_at",sa.DateTime(timezone=True),nullable=True),
        sa.Column("archived_by",sa.String(200),nullable=False,server_default=""),
        sa.Column("archive_reason",sa.String(2000),nullable=False,server_default="")]:
        op.add_column("devices",column)


def downgrade():
    for name in ("archive_reason","archived_by","archived_at","updated_at","revision","notes","installation_location","serial_number","model","manufacturer"):
        op.drop_column("devices",name)
