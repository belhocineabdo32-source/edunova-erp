from __future__ import annotations

from sqlalchemy import (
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

# ADR-037 §4/§8 — ratified core-table shape, 1:1 with the live legacy
# ``students`` table (created by the initial schema; additive columns
# ``tenant_id`` + ``version`` + tenant index + unique
# ``uq_students_school_id_student_code`` from migration
# e4f8a1b2c9d6 ``bcmp010_student_modernization`` — R-5/R-2). FKs live in
# PG (school anchor + the certified enrollments/admission_requests/
# assessment_results student anchors) — the core table mirrors the shape
# only (BCMP-002/003/004/005/006/007/008/009 precedent). The enums map
# to the live PG enums ``gender`` (MALE/FEMALE) and ``studentstatus``
# (ACTIVE/SUSPENDED/GRADUATED/TRANSFERRED), ``create_type=False`` — the
# types are created by the initial schema; sqlite compiles to VARCHAR
# (BCMP-006 precedent). Unique (school_id, student_code) lives in PG —
# inlined for the sqlite test schema (BCMP-006 precedent). Tenant-by-
# construction: ``tenant_id`` NOT NULL, mirroring legacy ``school_id``
# (ADR-027 — the mapper writes BOTH columns from the aggregate's tenant
# — single writer, no drift; BCMP-004/008/009 precedent).
metadata = MetaData()

student_gender_type = PgEnum(
    "MALE", "FEMALE",
    name="gender",
    create_type=False,
)

student_status_type = PgEnum(
    "ACTIVE", "SUSPENDED", "GRADUATED", "TRANSFERRED",
    name="studentstatus",
    create_type=False,
)

students_table = Table(
    "students",
    metadata,
    Column("id", String(36), primary_key=True),
    # Legacy tenant column (NOT NULL, FK -> schools.id) — kept; the
    # mapper writes it from the aggregate tenant (ADR-027 zero-translation
    # mirror; BCMP-004/008/009 precedent).
    Column("school_id", String(36), nullable=False),
    Column("student_code", String(30), nullable=False),
    # RATIFIED identifier system (migration m8d3e5f7a9b1): historical /
    # source-system student identifier preserved separately from the
    # canonical generated STU-YYYY-NNNNNN (student_code). Nullable —
    # existing/imported rows keep their historical student_code in
    # student_code and no invented legacy value.
    Column("legacy_source_code", String(50), nullable=True),
    Column("first_name", String(100), nullable=False),
    Column("last_name", String(100), nullable=False),
    # GO — EXECUTE — Student Identity & Registration Arabic Name Fields
    # (2026-08-20): independent, NULLABLE Arabic identity attributes. Added
    # by migration d4e5f6a7b8c9. Not derived from first_name/last_name;
    # accepted as Unicode; never auto-generated/inferred.
    Column("first_name_ar", String(100), nullable=True),
    Column("last_name_ar", String(100), nullable=True),
    Column("gender", student_gender_type, nullable=False),
    Column("birth_date", Date, nullable=True),
    Column("email", String(255), nullable=True),
    Column("phone", String(30), nullable=True),
    Column("address", String(255), nullable=True),
    Column("guardian_name", String(150), nullable=True),
    Column("guardian_phone", String(30), nullable=True),
    Column("enrollment_date", Date, nullable=False),
    Column("status", student_status_type, nullable=False),
    Column("created_at", DateTime(), nullable=False),
    Column("updated_at", DateTime(), nullable=False),
    # ADR-037 §8 — additive modernization columns (migration
    # e4f8a1b2c9d6; R-5). Unique (school_id, student_code) is inlined
    # for the sqlite test schema (R-2 dual enforcement; the live PG
    # constraint is created by the migration).
    Column("tenant_id", String(36), nullable=False),
    Column("version", Integer, nullable=False),
    # BCMP-006 precedent — inlined for sqlite; PG carries the named
    # constraint ``uq_students_school_id_student_code`` (R-2).
    UniqueConstraint(
        "school_id", "student_code",
        name="uq_students_school_id_student_code",
    ),
)
