"""``identifier_sequences`` — concurrency-safe identifier counters.

RATIFIED design (governance/EDUNOVA_EDUCATIONAL_SEGMENT_AND_IDENTIFIER_SEQUENCE_TECHNICAL_DESIGN.md):

* one row per allocation scope: student/enrollment are scoped by
  (tenant, year); groups are scoped by (tenant, subject, segment, level)
  expressed as ``sequence_kind='group'`` with ``year=0`` and the
  composite ``scope_key``.
* the increment MUST be atomic: ``INSERT … ON CONFLICT DO UPDATE SET
  current_value = current_value + 1 … RETURNING current_value`` (see the
  repository). ``MAX(existing)+1`` and unsafe read-modify-write counters
  are explicitly prohibited.
* isolation: tenant_id is part of the allocation unit's unique key.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
)

metadata = MetaData()

identifier_sequences_table = Table(
    "identifier_sequences",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("sequence_kind", String(20), nullable=False),
    # Calendar year of creation for student/enrollment; 0 (constant) for
    # the group sequence whose scope is carried entirely in scope_key.
    Column("year", Integer, nullable=False, server_default="0"),
    Column("scope_key", String(120), nullable=False, server_default=""),
    Column("current_value", Integer, nullable=False, server_default="0"),
    Column("created_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)),
    Column("updated_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)),
    UniqueConstraint(
        "tenant_id",
        "sequence_kind",
        "year",
        "scope_key",
        name="uq_identifier_sequences_scope",
    ),
    Index("ix_identifier_sequences_tenant_kind_year", "tenant_id", "sequence_kind", "year"),
)
