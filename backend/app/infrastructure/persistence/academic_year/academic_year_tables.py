from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ENUM as PgEnum

# ADR-038 §4/§8 — ratified core-table shape, 1:1 with the live legacy
# ``academic_years`` table (created by the initial schema; additive
# columns ``tenant_id`` + ``version`` + tenant index from migration
# <rev> ``bcmp011_academic_year_modernization`` — R-5). FKs live in PG
# (school anchor + the legacy classes academic_year anchor) — the core
# table mirrors the shape only (BCMP-002…010 precedent). The enum maps
# to the live PG enum ``academicyearstatus``
# (PLANNED/ACTIVE/CLOSED/ARCHIVED), ``create_type=False`` — the type is
# created by the initial schema; sqlite compiles to VARCHAR (BCMP-006
# precedent). Unique (school_id, name) lives in PG (``uq_school_academic_year``
# — pre-existing, ADR-038 R-2 dual enforcement) — inlined for the
# sqlite test schema (BCMP-006 precedent). Tenant-by-construction:
# ``tenant_id`` NOT NULL, mirroring legacy ``school_id`` (ADR-027 — the
# mapper writes BOTH columns from the aggregate's tenant — single
# writer, no drift; BCMP-004/008/009/010 precedent).
metadata = MetaData()

academic_year_status_type = PgEnum(
    "PLANNED", "ACTIVE", "CLOSED", "ARCHIVED",
    name="academicyearstatus",
    create_type=False,
)

academic_years_table = Table(
    "academic_years",
    metadata,
    Column("id", String(36), primary_key=True),
    # Legacy tenant column (NOT NULL, FK -> schools.id) — kept; the
    # mapper writes it from the aggregate tenant (ADR-027 zero-translation
    # mirror; BCMP-004/008/009/010 precedent).
    Column("school_id", String(36), nullable=False),
    Column("name", String(50), nullable=False),
    Column("start_date", Date, nullable=False),
    Column("end_date", Date, nullable=False),
    Column("status", academic_year_status_type, nullable=False),
    Column("is_current", Boolean, nullable=False),
    Column("created_at", DateTime(), nullable=False),
    Column("updated_at", DateTime(), nullable=False),
    # ADR-038 §8 — additive modernization columns (migration
    # <rev>; R-5). Unique (school_id, name) is inlined for the sqlite
    # test schema (R-2 dual enforcement; the live PG constraint
    # ``uq_school_academic_year`` pre-exists).
    Column("tenant_id", String(36), nullable=False),
    Column("version", Integer, nullable=False),
    # BCMP-006 precedent — inlined for sqlite; PG carries the named
    # pre-existing constraint ``uq_school_academic_year`` (R-2).
    UniqueConstraint(
        "school_id", "name",
        name="uq_school_academic_year",
    ),
)
