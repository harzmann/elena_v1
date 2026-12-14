"""Service numbers and call display metadata, separate from P100 identities."""
from alembic import op
import sqlalchemy as sa
revision = "d93f0d220003"
down_revision = "c82f0d220002"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("service_numbers",sa.Column("id",sa.String(36),primary_key=True),sa.Column("endpoint",sa.String(60),nullable=False),sa.Column("phone_number",sa.String(32),nullable=False),sa.Column("name",sa.String(160),nullable=False),sa.Column("operators",sa.JSON(),nullable=False),sa.Column("enabled",sa.Boolean(),nullable=False),sa.UniqueConstraint("endpoint","phone_number"))
    for name,length in (("caller_number",80),("called_number",32),("service_name",160)):
        op.add_column("calls",sa.Column(name,sa.String(length),nullable=False,server_default=""))

def downgrade():
    for name in ("service_name","called_number","caller_number"):op.drop_column("calls",name)
    op.drop_table("service_numbers")
