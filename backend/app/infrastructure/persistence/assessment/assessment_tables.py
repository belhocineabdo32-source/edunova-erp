from __future__ import annotations

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ENUM as PgEnum

# ADR-034 §5.2/§11 — ratified greenfield core tables (created by migration
# b5f9d3e7c1a2 ``bcmp007_assessment_greenfield``; FKs live in PG — core
# tables mirror shapes only, BCMP-002/003/004/005/006 precedent). Status
# maps to the new PG enum ``assessmentstatus`` (SCHEDULED/IN_PROGRESS/
# COMPLETED/PUBLISHED, ``create_type=False`` — the type is created by the
# migration; sqlite compiles to VARCHAR). Tenant-by-construction:
# ``tenant_id`` NOT NULL from day one (R-1 — greenfield; no school_id
# alias — no legacy reader exists).
metadata = MetaData()

assessment_status_type = PgEnum(
    "SCHEDULED", "IN_PROGRESS", "COMPLETED", "PUBLISHED",
    name="assessmentstatus",
    create_type=False,
)

assessments_table = Table(
    "assessments",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    # D2-C Subject-only assessment anchor (migration d2a1b2c3d4e5). Existing
    # assessments remain NULL; no Subject is inferred or backfilled.
    Column("subject_id", String(36), nullable=True),
    # Reference identity (ADR-034 §8, relaxed by owner decision D2-C) —
    # Program/Level are NULL for Subject-only assessments; group remains
    # empty-safe.
    Column("program_id", String(36), nullable=True),
    Column("level_id", String(36), nullable=True),
    Column("group_id", String(36), nullable=True),
    Column("status", assessment_status_type, nullable=False),
    # Ratified scheduling field (ADR-034 §5.2 — typed DATE).
    Column("scheduled_date", Date, nullable=True),
    # ConcurrencyToken (ADR-028 P4).
    Column("version", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

assessment_results_table = Table(
    "assessment_results",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("assessment_id", String(36), nullable=False),
    # Reference identity (ADR-034 §8) — FK anchor to `students` (R-2).
    Column("student_id", String(36), nullable=False),
    # Ratified outcome fields (ADR-034 §5.3) — nullable until recorded.
    Column("overall_score", Numeric(6, 2), nullable=True),
    Column("overall_grade", String(2), nullable=True),
    Column("pass_fail", String(5), nullable=True),
    Column("teacher_comments", Text, nullable=True),
    # Ambient ICurrentUser identity + audit (empty-safe).
    Column("recorded_by", String(100), nullable=True),
    Column("recorded_at", DateTime(timezone=True), nullable=True),
    # One result per student per assessment (ADR-034 §5.3; island entity
    # invariant). Inline for sqlite test schema; the PG migration creates
    # the named constraint ``uq_assessment_result_per_student`` (sqlite
    # cannot ALTER ADD CONSTRAINT — BCMP-006 precedent).
    UniqueConstraint(
        "assessment_id", "student_id", name="uq_assessment_result_per_student"
    ),
)

assessment_notes_table = Table(
    "assessment_notes",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("assessment_id", String(36), nullable=False),
    Column("content", String(2000), nullable=False),
    # Ambient ICurrentUser identity (empty-safe; no actor column).
    Column("created_by", String(100), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)