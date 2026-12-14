"""Portal managed SIP connections; secrets use an external encryption key."""

from alembic import op
import sqlalchemy as sa

revision = "ea4f0d220004"
down_revision = "d93f0d220003"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "sip_connections",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("endpoint", sa.String(60), nullable=False, unique=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column("encrypted_secrets", sa.Text(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("applied_revision", sa.Integer(), nullable=False),
        sa.Column("apply_state", sa.String(30), nullable=False),
        sa.Column("apply_error", sa.String(200), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("sip_connections")
