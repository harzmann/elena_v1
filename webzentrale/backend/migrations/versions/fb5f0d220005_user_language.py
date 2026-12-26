"""Store each user's UI language independently of customer memberships."""
from alembic import op
import sqlalchemy as sa

revision = "fb5f0d220005"
down_revision = "ea4f0d220004"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "user_preferences",
        sa.Column("subject", sa.String(200), primary_key=True),
        sa.Column("language", sa.String(2), nullable=False, server_default="de"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("language IN ('de', 'en')", name="ck_user_preference_language"),
    )


def downgrade():
    op.drop_table("user_preferences")
