from __future__ import annotations

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
)

# ADR-045 T0 — Idempotency foundation for future document generation
# operations. Generic lifecycle only (PENDING/COMPLETED/FAILED) — no
# business operation logic.
metadata = MetaData()

generation_request_table = Table(
    "document_generation_requests",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("idempotency_key", String(200), nullable=False),
    Column("operation_type", String(50), nullable=False),
    Column("status", String(20), nullable=False),
    Column("result_ref", String(200), nullable=True),
    Column("request_ref", String(200), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True), nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("version", Integer, nullable=False),
    UniqueConstraint(
        "tenant_id", "idempotency_key",
        name="uq_generation_request_key_per_tenant",
    ),
)
