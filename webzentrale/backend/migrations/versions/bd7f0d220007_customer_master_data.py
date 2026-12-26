"""Copyright (c) 2026 Jörg Harzmann. Customer master data, reversible archive and scoped communication history."""
from alembic import op
import sqlalchemy as sa

revision = "bd7f0d220007"
down_revision = "ac6f0d220006"
branch_labels = None
depends_on = None


def upgrade():
    columns = [
        sa.Column("customer_number",sa.String(50),nullable=True),
        sa.Column("address",sa.JSON(),nullable=False,server_default=sa.text("'{}'")),
        sa.Column("billing_address",sa.JSON(),nullable=True),
        sa.Column("contacts",sa.JSON(),nullable=False,server_default=sa.text("'[]'")),
        sa.Column("notes",sa.Text(),nullable=False,server_default=""),
        sa.Column("revision",sa.Integer(),nullable=False,server_default="1"),
        sa.Column("updated_at",sa.DateTime(timezone=True),nullable=True),
        sa.Column("archived_at",sa.DateTime(timezone=True),nullable=True),
    ]
    columns += [sa.Column(name,sa.String(length),nullable=False,server_default="") for name,length in
                [("phone",80),("email",254),("website",500),("vat_id",50),("archived_by",200),("archive_reason",2000)]]
    for column in columns: op.add_column("customers",column)
    op.execute("UPDATE customers SET updated_at = created_at")
    op.create_index("uq_customer_number","customers",["customer_number"],unique=True)
    op.create_table("customer_communications",
        sa.Column("id",sa.String(36),primary_key=True),
        sa.Column("customer_id",sa.String(36),sa.ForeignKey("customers.id"),nullable=False),
        sa.Column("channel",sa.String(20),nullable=False),sa.Column("direction",sa.String(12),nullable=False),
        sa.Column("subject",sa.String(200),nullable=False),sa.Column("body",sa.Text(),nullable=False),
        sa.Column("contact_id",sa.String(36),nullable=True),sa.Column("contact_name",sa.String(160),nullable=False),
        sa.Column("occurred_at",sa.DateTime(timezone=True),nullable=False),
        sa.Column("author",sa.String(200),nullable=False),sa.Column("author_name",sa.String(160),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    op.create_index("ix_customer_communication_page","customer_communications",["customer_id","created_at","id"])


def downgrade():
    op.drop_index("ix_customer_communication_page",table_name="customer_communications")
    op.drop_table("customer_communications")
    op.drop_index("uq_customer_number",table_name="customers")
    for name in ("archive_reason","archived_by","vat_id","website","email","phone","archived_at","updated_at","revision","notes","contacts","billing_address","address","customer_number"):
        op.drop_column("customers",name)
