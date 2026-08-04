from __future__ import annotations

from sqlalchemy import Column, DateTime, MetaData, String, Table

# ADR-033 §5.3/§11 — ratified supporting leaf table (created by migration
# a4e8c2f9b1d6). FK to ``admission_requests`` (ON DELETE CASCADE mirrors the
# island contract; the DDD repository guards deletion itself — ADR-033
# §5.5). No version column (ADR-033 §11 — leaf, no optimistic locking).
metadata = MetaData()

admission_notes_table = Table(
    "admission_notes",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("admission_request_id", String(36), nullable=False),
    Column("content", String(2000), nullable=False),
    Column("created_by", String(100), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)