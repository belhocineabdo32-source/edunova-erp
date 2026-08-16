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

# ADR-044 Phase 1 (Q3) — ``scopes`` production-anchored table (Level →
# 0..N Scope/Unit). Mirrors the Level column conventions; uniqueness per
# level (``uq_scope_code_per_level``). Academic curriculum scope — NOT the
# lesson-level unit_number label.
metadata = MetaData()

scope_table = Table(
    "scopes",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("school_id", String(36), nullable=False),
    Column("level_id", String(36), nullable=False),
    Column("code", String(20), nullable=False),
    Column("name", String(100), nullable=False),
    Column("description", String(255), nullable=True),
    Column("display_order", Integer, nullable=False),
    Column("is_active", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("created_by", String(36), nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("updated_by", String(36), nullable=True),
    Column("tenant_id", String(36), nullable=False),
    Column("version", Integer, nullable=False),
    UniqueConstraint(
        "level_id", "code", name="uq_scope_code_per_level"
    ),
)
