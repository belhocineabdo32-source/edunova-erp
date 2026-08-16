from __future__ import annotations

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    Text,
)

# ADR-045 T3 — generic Official Document foundation tables.
# No certificate/receipt/completion/payment fields (T4/T5 own those).
metadata = MetaData()

official_documents_table = Table(
    "official_documents",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("document_type", String(50), nullable=False),
    Column("source_ref", String(200), nullable=True),
    Column("snapshot_id", String(36), nullable=True),
    Column("artifact_storage_key", String(512), nullable=False),
    Column("sha256", String(64), nullable=False),
    Column("mime", String(100), nullable=False),
    Column("size", Integer, nullable=False),
    Column("lifecycle", String(20), nullable=False),
    Column("retention_class", String(50), nullable=False),
    Column("retention_policy_ref", String(100), nullable=True),
    Column("replaces_document_id", String(36), nullable=True),
    Column("generated_at", DateTime(timezone=True), nullable=True),
    Column("generated_by", String(36), nullable=True),
    Column("finalized_at", DateTime(timezone=True), nullable=True),
    Column("finalized_by", String(36), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("version", Integer, nullable=False),
)

official_document_snapshots_table = Table(
    "official_document_snapshots",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("document_id", String(36), nullable=False),
    Column("template_id", String(36), nullable=False),
    Column("template_version", Integer, nullable=False),
    Column("template_definition", Text, nullable=False),
    Column("locale", String(20), nullable=False),
    Column("asset_versions", Text, nullable=False),
    Column("parameters", Text, nullable=False),
    Column("source_context", Text, nullable=False),
    Column("rendering_metadata", Text, nullable=False),
    Column("generated_at", DateTime(timezone=True), nullable=True),
)

document_audit_events_table = Table(
    "document_audit_events",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("event", String(50), nullable=False),
    Column("document_id", String(36), nullable=False),
    Column("actor", String(36), nullable=True),
    Column("details", Text, nullable=True),
    Column("occurred_at", DateTime(timezone=True), nullable=False),
)
