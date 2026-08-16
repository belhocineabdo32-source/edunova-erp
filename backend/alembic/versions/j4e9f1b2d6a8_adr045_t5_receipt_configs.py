"""ADR-045 T5 — Payment Receipt configuration.

Additive-only migration creating ``receipt_configs`` (per-tenant receipt
template + locale + OPTIONAL numbering — ADR-045 Q9). Receipts
themselves reuse the T3 ``official_documents``/``official_document_snapshots``
tables with document_type='payment_receipt' — no receipt artifact table.
Downgrade drops exactly this table.
"""

import sqlalchemy as sa
from alembic import op

revision = "j4e9f1b2d6a8"
down_revision = "i3d8f0a1c5e7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "receipt_configs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("template_id", sa.String(length=36), nullable=False),
        sa.Column("template_version", sa.Integer(), nullable=False),
        sa.Column("locale", sa.String(length=20), nullable=True),
        sa.Column("numbering_enabled", sa.Boolean(), nullable=False),
        sa.Column("numbering_prefix", sa.String(length=20), nullable=False),
        sa.Column("next_sequence", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_receipt_configs_tenant_id"),
        "receipt_configs", ["tenant_id"], unique=True,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_receipt_configs_tenant_id"), table_name="receipt_configs")
    op.drop_table("receipt_configs")
