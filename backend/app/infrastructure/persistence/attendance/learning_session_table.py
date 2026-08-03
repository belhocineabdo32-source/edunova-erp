from __future__ import annotations

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
)

# ADR-032 §4.3 — production-anchored core table (live `learning_sessions`
# shape verified in BCMP-005 Discovery §2.2 + additive version/tenant_id from
# migration 7b1e5d9c2a83). FKs live in PG (migration ff5db1e83255); core table
# mirrors shapes only (BCMP-002/003/004 precedent).
metadata = MetaData()

learning_session_table = Table(
    "learning_sessions",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("school_id", String(36), nullable=False),
    Column("group_id", String(36), nullable=False),
    Column("starts_at", DateTime, nullable=False),
    Column("duration_minutes", Integer, nullable=False),
    Column("room", String(100), nullable=True),
    Column("lesson", String(255), nullable=True),
    Column("homework", String(500), nullable=True),
    Column("notes", String(1000), nullable=True),
    Column("created_at", DateTime, nullable=False),
    Column("updated_at", DateTime, nullable=False),
    # BCMP-005 additive (ADR-032 §8): tenant mirror + ConcurrencyToken.
    Column("tenant_id", String(36), nullable=False),
    Column("version", Integer, nullable=False),
)
