"""ADR-045 T3 — generic Official Document foundation.

Additive-only migration creating:

  * ``official_documents``           — business-neutral official document
                                      records (lifecycle GENERATED → FINAL,
                                      immutable artifact reference with
                                      SHA-256/MIME/size, retention metadata,
                                      optional generic replacement ref)
  * ``official_document_snapshots``  — structured historical snapshots
                                      (template version + full definition
                                      content + locale + asset hashes +
                                      parameters + source context + render
                                      metadata at generation time) — ADR-044
                                      Q12
  * ``document_audit_events``        — tenant-scoped append-only document
                                      audit (no sensitive payloads)

No certificate/receipt/completion/payment/QR tables (T4/T5/T7).
Downgrade drops exactly these three tables.
"""

import sqlalchemy as sa
from alembic import op

revision = "i3d8f0a1c5e7"
down_revision = "h1c6e7f9b2d4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "official_documents",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("document_type", sa.String(length=50), nullable=False),
        sa.Column("source_ref", sa.String(length=200), nullable=True),
        sa.Column("snapshot_id", sa.String(length=36), nullable=True),
        sa.Column("artifact_storage_key", sa.String(length=512), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("mime", sa.String(length=100), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("lifecycle", sa.String(length=20), nullable=False),
        sa.Column("retention_class", sa.String(length=50), nullable=False),
        sa.Column("retention_policy_ref", sa.String(length=100), nullable=True),
        sa.Column("replaces_document_id", sa.String(length=36), nullable=True),
        sa.Column("generated_at", sa.DateTime(), nullable=True),
        sa.Column("generated_by", sa.String(length=36), nullable=True),
        sa.Column("finalized_at", sa.DateTime(), nullable=True),
        sa.Column("finalized_by", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_official_documents_tenant_id"),
        "official_documents", ["tenant_id"], unique=False,
    )

    op.create_table(
        "official_document_snapshots",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("document_id", sa.String(length=36), nullable=False),
        sa.Column("template_id", sa.String(length=36), nullable=False),
        sa.Column("template_version", sa.Integer(), nullable=False),
        sa.Column("template_definition", sa.Text(), nullable=False),
        sa.Column("locale", sa.String(length=20), nullable=False),
        sa.Column("asset_versions", sa.Text(), nullable=False),
        sa.Column("parameters", sa.Text(), nullable=False),
        sa.Column("source_context", sa.Text(), nullable=False),
        sa.Column("rendering_metadata", sa.Text(), nullable=False),
        sa.Column("generated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_official_document_snapshots_tenant_id"),
        "official_document_snapshots", ["tenant_id"], unique=False,
    )
    op.create_index(
        op.f("ix_official_document_snapshots_document_id"),
        "official_document_snapshots", ["document_id"], unique=False,
    )

    op.create_table(
        "document_audit_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("event", sa.String(length=50), nullable=False),
        sa.Column("document_id", sa.String(length=36), nullable=False),
        sa.Column("actor", sa.String(length=36), nullable=True),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("occurred_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_document_audit_events_tenant_id"),
        "document_audit_events", ["tenant_id"], unique=False,
    )
    op.create_index(
        op.f("ix_document_audit_events_document_id"),
        "document_audit_events", ["document_id"], unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_document_audit_events_document_id"),
        table_name="document_audit_events",
    )
    op.drop_index(
        op.f("ix_document_audit_events_tenant_id"),
        table_name="document_audit_events",
    )
    op.drop_table("document_audit_events")
    op.drop_index(
        op.f("ix_official_document_snapshots_document_id"),
        table_name="official_document_snapshots",
    )
    op.drop_index(
        op.f("ix_official_document_snapshots_tenant_id"),
        table_name="official_document_snapshots",
    )
    op.drop_table("official_document_snapshots")
    op.drop_index(
        op.f("ix_official_documents_tenant_id"),
        table_name="official_documents",
    )
    op.drop_table("official_documents")
