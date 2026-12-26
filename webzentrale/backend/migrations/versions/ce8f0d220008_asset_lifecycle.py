"""Copyright (c) 2026 Jörg Harzmann. Add asset archive metadata without changing devices or history."""
from alembic import op
import sqlalchemy as sa

revision="ce8f0d220008"
down_revision="bd7f0d220007"
branch_labels=None
depends_on=None


def upgrade():
    for column in [sa.Column("revision",sa.Integer(),nullable=False,server_default="1"),
        sa.Column("updated_at",sa.DateTime(timezone=True),nullable=True),
        sa.Column("archived_at",sa.DateTime(timezone=True),nullable=True),
        sa.Column("archived_by",sa.String(200),nullable=False,server_default=""),
        sa.Column("archive_reason",sa.String(2000),nullable=False,server_default="")]:
        op.add_column("assets",column)


def downgrade():
    for name in ("archive_reason","archived_by","archived_at","updated_at","revision"):
        op.drop_column("assets",name)
