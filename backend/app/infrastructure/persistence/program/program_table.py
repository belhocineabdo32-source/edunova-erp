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

# ADR-031 §4.2 — production-anchored core table (live `programs` shape
# verified in BCMP-004 Discovery + additive version/tenant_id from migration
# 6c3e8f2a91b4). FKs live in PG (migration ff5db1e83255); core table mirrors
# shapes only (BCMP-002/003 precedent).
metadata = MetaData()

program_table = Table(
    "programs",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("school_id", String(36), nullable=False),
    Column("code", String(20), nullable=False),
    Column("name", String(100), nullable=False),
    Column("description", String(255), nullable=True),
    Column("display_order", Integer, nullable=False),
    Column("is_active", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("created_by", String(36), nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("updated_by", String(36), nullable=True),
    # BCMP-004 additive (ADR-031 §7): tenant mirror + ConcurrencyToken.
    Column("tenant_id", String(36), nullable=False),
    Column("version", Integer, nullable=False),
    UniqueConstraint(
        "school_id", "code", name="uq_program_code_per_school"
    ),
)