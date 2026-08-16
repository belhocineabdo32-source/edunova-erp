from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
)

# ADR-045 T0/TQ2 — Typed Data Source Catalog foundation. Definitions hold
# METADATA ONLY (schema/parameters/capability/retrieval ref). There are NO
# sql/query/expression/exec columns — raw SQL and arbitrary execution are
# structurally impossible (Q15).
metadata = MetaData()

data_source_table = Table(
    "document_data_sources",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("source_code", String(50), nullable=False),
    Column("result_schema", Text, nullable=False),
    Column("parameters", Text, nullable=False),
    Column("required_capability", String(100), nullable=False),
    Column("retrieval_ref", String(200), nullable=False),
    Column("is_active", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("created_by", String(36), nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("updated_by", String(36), nullable=True),
    Column("version", Integer, nullable=False),
    UniqueConstraint(
        "tenant_id", "source_code", name="uq_document_data_source_code_per_tenant"
    ),
)
