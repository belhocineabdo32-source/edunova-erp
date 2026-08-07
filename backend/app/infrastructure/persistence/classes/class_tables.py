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

# ADR-039 §8 — ratified core-table shape, 1:1 with the live legacy
# ``classes`` table (created by the initial schema; additive columns
# ``tenant_id`` + ``version`` + tenant index from migration
# a98ef970128f ``bcmp012_classes_modernization`` — R-5). FKs live in PG
# (school anchor + program/academic_year identity anchors) — the core
# table mirrors the shape only (BCMP-002…011 precedent). No PG enum
# exists on the catalog (R-8 — N/A; ``is_active`` boolean only).
# ``uq_class_code_per_school (school_id, code)`` pre-exists in the live
# PG schema (E-1) — inlined for the sqlite test schema (BCMP-006
# precedent; R-01 dual enforcement — the DB half pre-solved, nothing
# added by R-5). Tenant-by-construction: ``tenant_id`` NOT NULL,
# mirroring legacy ``school_id`` (ADR-027 — the mapper writes BOTH
# columns from the aggregate's tenant — single writer, no drift;
# BCMP-004/008/009/010/011 precedent).
metadata = MetaData()

classes_table = Table(
    "classes",
    metadata,
    Column("id", String(36), primary_key=True),
    # Legacy tenant column (NOT NULL, FK -> schools.id) — kept; the
    # mapper writes it from the aggregate tenant (ADR-027 zero-
    # translation mirror; BCMP-004/008/009/010/011 precedent).
    Column("school_id", String(36), nullable=False),
    # Identity-only anchors (R-9): Program / Academic Year identities —
    # no data duplication, no navigation (parity probes are COUNTs).
    Column("program_id", String(36), nullable=False),
    Column("academic_year_id", String(36), nullable=False),
    Column("code", String(20), nullable=False),
    Column("name", String(100), nullable=False),
    Column("description", String(255), nullable=True),
    Column("capacity", Integer, nullable=False),
    Column("display_order", Integer, nullable=False),
    Column("is_active", Boolean, nullable=False),
    Column("created_at", DateTime(), nullable=False),
    Column("updated_at", DateTime(), nullable=False),
    # ADR-039 §8 — additive modernization columns (migration
    # a98ef970128f; R-5). No unique to add — ``uq_class_code_per_school``
    # pre-exists (E-1; inlined for the sqlite test schema).
    Column("tenant_id", String(36), nullable=False),
    Column("version", Integer, nullable=False),
    UniqueConstraint(
        "school_id", "code",
        name="uq_class_code_per_school",
    ),
)