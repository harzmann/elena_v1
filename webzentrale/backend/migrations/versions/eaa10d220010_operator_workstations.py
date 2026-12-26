"""Copyright (c) 2026 Jörg Harzmann. Operator presence with persistent call reservation; no changes to emergency or device history."""
from alembic import op
import sqlalchemy as sa
from elena.db import UTCDateTime
revision="eaa10d220010"
down_revision="df9f0d220009"
branch_labels=None
depends_on=None


def upgrade():
    op.create_table("operator_sessions",
        sa.Column("id",sa.String(36),primary_key=True),
        sa.Column("subject",sa.String(200),nullable=False),
        sa.Column("mode",sa.String(20),nullable=False),
        sa.Column("phone_claimed",sa.Boolean(),nullable=False),
        sa.Column("phone_registered",sa.Boolean(),nullable=False),
        sa.Column("microphone_ready",sa.Boolean(),nullable=False),
        sa.Column("output_ready",sa.Boolean(),nullable=False),
        sa.Column("audio_confirmed",sa.Boolean(),nullable=False),
        sa.Column("audio_issue",sa.String(40),nullable=False),
        sa.Column("heartbeat_sequence",sa.Integer(),nullable=False),
        sa.Column("active_call_id",sa.String(120),sa.ForeignKey("calls.id"),nullable=True),
        sa.Column("last_seen",UTCDateTime(),nullable=True))
    op.create_index("ix_operator_sessions_subject","operator_sessions",["subject"])


def downgrade():
    op.drop_index("ix_operator_sessions_subject",table_name="operator_sessions")
    op.drop_table("operator_sessions")
