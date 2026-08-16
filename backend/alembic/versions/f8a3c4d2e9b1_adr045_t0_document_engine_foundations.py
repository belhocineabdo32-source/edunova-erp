"""ADR-045 T0 — Generic Document Engine foundations.

Additive-only migration creating the three foundation tables:

  * ``document_metadata``          — generic stored/generated document
                                     metadata (tenant-scoped; storage_key
                                     unique; sha256/mime/size; immutable
                                     final-artifact semantics flag)
  * ``document_data_sources``      — Typed Data Source Catalog foundation
                                     (tenant-scoped; code unique per
                                     tenant; schema/parameters/retrieval
                                     ref metadata ONLY — no SQL/query
                                     columns exist by design, Q15)
  * ``document_generation_requests`` — Idempotency foundation
                                     (tenant-scoped; idempotency_key
                                     unique per tenant; PENDING/COMPLETED/
                                     FAILED lifecycle)

No business capability tables (no certificates/receipts/reports/
templates/QR) — those belong to later authorized phases. Downgrade
drops exactly these three tables (and their indexes).
"""

import sqlalchemy as sa
from alembic import op

revision = "f8a3c4d2e9b1"
down_revision = "e7a4b2c1d5f6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "document_metadata",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("document_type", sa.String(length=50), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("mime", sa.String(length=100), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("immutable", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("updated_by", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key", name="uq_document_metadata_storage_key"),
    )
    op.create_index(
        op.f("ix_document_metadata_tenant_id"),
        "document_metadata", ["tenant_id"], unique=False,
    )

    op.create_table(
        "document_data_sources",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("source_code", sa.String(length=50), nullable=False),
        sa.Column("result_schema", sa.Text(), nullable=False),
        sa.Column("parameters", sa.Text(), nullable=False),
        sa.Column("required_capability", sa.String(length=100), nullable=False),
        sa.Column("retrieval_ref", sa.String(length=200), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("updated_by", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id", "source_code",
            name="uq_document_data_source_code_per_tenant",
        ),
    )
    op.create_index(
        op.f("ix_document_data_sources_tenant_id"),
        "document_data_sources", ["tenant_id"], unique=False,
    )

    op.create_table(
        "document_generation_requests",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("idempotency_key", sa.String(length=200), nullable=False),
        sa.Column("operation_type", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("result_ref", sa.String(length=200), nullable=True),
        sa.Column("request_ref", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id", "idempotency_key",
            name="uq_generation_request_key_per_tenant",
        ),
    )
    op.create_index(
        op.f("ix_document_generation_requests_tenant_id"),
        "document_generation_requests", ["tenant_id"], unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_document_generation_requests_tenant_id"),
        table_name="document_generation_requests",
    )
    op.drop_table("document_generation_requests")
    op.drop_index(
        op.f("ix_document_data_sources_tenant_id"),
        table_name="document_data_sources",
    )
    op.drop_table("document_data_sources")
    op.drop_index(
        op.f("ix_document_metadata_tenant_id"),
        table_name="document_metadata",
    )
    op.drop_table("document_metadata")
