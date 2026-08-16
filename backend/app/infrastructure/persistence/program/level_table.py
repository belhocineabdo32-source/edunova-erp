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

# ADR-044 Phase 1 (Q2) — ``levels.curriculum_id`` replaces ``program_id`` as
# the authoritative parent (Program → Curriculum → Level; governance:
# ADR-044 §11 Q2 + migration e7a4b2c1d5f6). The historical ADR-031 §4.3
# program-owned shape is superseded; uniqueness is per-curriculum
# (``uq_level_code_per_curriculum``). Core table mirrors PG shapes only.
metadata = MetaData()

level_table = Table(
    "levels",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("school_id", String(36), nullable=False),
    Column("curriculum_id", String(36), nullable=False),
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
        "curriculum_id", "code", name="uq_level_code_per_curriculum"
    ),
)
