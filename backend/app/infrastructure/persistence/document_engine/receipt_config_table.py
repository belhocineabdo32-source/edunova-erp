from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
)

# ADR-045 T5 — per-tenant Payment Receipt configuration (template +
# optional numbering). No receipt artifact table — receipts reuse the T3
# official_documents + snapshots + T0 artifact storage.
metadata = MetaData()

receipt_config_table = Table(
    "receipt_configs",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("template_id", String(36), nullable=False),
    Column("template_version", Integer, nullable=False),
    Column("locale", String(20), nullable=True),
    Column("numbering_enabled", Boolean, nullable=False),
    Column("numbering_prefix", String(20), nullable=False),
    Column("next_sequence", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("version", Integer, nullable=False),
)
