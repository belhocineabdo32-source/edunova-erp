"""ADR-045 T2 — Report / Operational Form configurations.

Additive-only migration creating ``report_definitions`` (category
discriminant REPORT | OPERATIONAL_FORM; references template version +
typed data source code; default parameters + optional structured Excel
schema). No official-document/certificate/receipt/QR tables (T3+).
Downgrade drops exactly this table.
"""

import sqlalchemy as sa
from alembic import op

revision = "h1c6e7f9b2d4"
down_revision = "g9b5d6e8f1a3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "report_definitions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("category", sa.String(length=20), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("data_source_code", sa.String(length=100), nullable=False),
        sa.Column("template_id", sa.String(length=36), nullable=False),
        sa.Column("template_version", sa.Integer(), nullable=False),
        sa.Column("default_parameters", sa.Text(), nullable=False),
        sa.Column("excel_schema", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("updated_by", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id", "category", "code",
            name="uq_report_definition_code_per_category_tenant",
        ),
    )
    op.create_index(
        op.f("ix_report_definitions_tenant_id"),
        "report_definitions", ["tenant_id"], unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_report_definitions_tenant_id"),
        table_name="report_definitions",
    )
    op.drop_table("report_definitions")
