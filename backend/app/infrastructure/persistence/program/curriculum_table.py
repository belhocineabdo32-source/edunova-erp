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

# ADR-044 Phase 1 (Q1) — ``curricula`` production-anchored table (Program →
# 0..N Curriculum). Mirrors the Program/Level column conventions: String(36)
# ids, school_id + tenant_id (ADR-027 zero-translation), version
# (ConcurrencyToken), boolean is_active only. Uniqueness per program
# (``uq_curriculum_code_per_program``).
metadata = MetaData()

curriculum_table = Table(
    "curricula",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("school_id", String(36), nullable=False),
    Column("program_id", String(36), nullable=False),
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
        "program_id", "code", name="uq_curriculum_code_per_program"
    ),
)
