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

# ADR-036 §4/§8 — ratified core-table shape, 1:1 with the live legacy
# ``subjects`` table (created by the initial schema; additive columns
# ``tenant_id`` + ``version`` from migration d7a1b2c3e4f5
# ``bcmp009_subject_modernization``). FKs live in PG (school anchor +
# the certified enrollments/groups subject anchors) — the core table
# mirrors the shape only (BCMP-002/003/004/005/006/007/008 precedent).
# No enum (``is_active`` is a plain boolean — ADR-036 §5). Unique
# (school_id, code) / (school_id, name) live in PG; inlined for the
# sqlite test schema (BCMP-006 precedent). Tenant-by-construction:
# ``tenant_id`` NOT NULL, mirroring legacy ``school_id`` (ADR-027 — the
# mapper writes BOTH columns from the aggregate's tenant — single
# writer, no drift; BCMP-004/008 precedent).
metadata = MetaData()

subjects_table = Table(
    "subjects",
    metadata,
    Column("id", String(36), primary_key=True),
    # Legacy tenant column (NOT NULL, FK -> schools.id) — kept; the
    # mapper writes it from the aggregate tenant (ADR-027 zero-translation
    # mirror; BCMP-004 precedent).
    Column("school_id", String(36), nullable=False),
    Column("code", String(20), nullable=False),
    Column("name", String(100), nullable=False),
    # RATIFIED canonical Group-code Subject Token (2026-08-19) —
    # system-level; nullable = unresolved (Group generation rejected).
    Column("token", String(4), nullable=True),
    Column("description", String(), nullable=True),
    Column("display_order", Integer, nullable=False),
    Column("color", String(20), nullable=True),
    Column("icon", String(100), nullable=True),
    Column("is_active", Boolean, nullable=False),
    Column("created_at", DateTime(), nullable=False),
    Column("created_by", String(36), nullable=True),
    Column("updated_at", DateTime(), nullable=False),
    Column("updated_by", String(36), nullable=True),
    # ADR-036 §8 — additive modernization columns.
    Column("tenant_id", String(36), nullable=False),
    Column("version", Integer, nullable=False),
)