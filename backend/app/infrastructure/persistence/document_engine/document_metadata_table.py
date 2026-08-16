from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
)

# ADR-045 T0 — generic document metadata foundation. No business fields of
# future domains (no certificate/receipt/report fields). storage_key is a
# tenant-scoped object key (NOT the authoritative identity — the record is).
metadata = MetaData()

document_metadata_table = Table(
    "document_metadata",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("document_type", String(50), nullable=False),
    Column("storage_key", String(512), nullable=False),
    Column("sha256", String(64), nullable=False),
    Column("mime", String(100), nullable=False),
    Column("size", Integer, nullable=False),
    Column("immutable", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("created_by", String(36), nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("updated_by", String(36), nullable=True),
    Column("version", Integer, nullable=False),
    UniqueConstraint("storage_key", name="uq_document_metadata_storage_key"),
)
