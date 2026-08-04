from __future__ import annotations

from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table
from sqlalchemy.dialects.postgresql import ENUM as PgEnum

# ADR-033 §5.2/§11 — ratified greenfield core table (created by migration
# a4e8c2f9b1d6 ``bcmp006_admission_greenfield``; FKs live in PG — core table
# mirrors shapes only, BCMP-002/003/004/005 precedent). Status maps to the
# new PG enum ``admissionstatus`` (NEW/ENROLLED/CANCELLED,
# ``create_type=False`` — the type is created by the migration; sqlite
# compiles to VARCHAR). Tenant-by-construction: ``tenant_id`` NOT NULL from
# day one (R-1 — greenfield; no school_id alias — no legacy reader exists).
metadata = MetaData()

admission_status_type = PgEnum(
    "NEW", "ENROLLED", "CANCELLED",
    name="admissionstatus",
    create_type=False,
)

admission_requests_table = Table(
    "admission_requests",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    # Applicant seed — shaped to the production `students` columns
    # (ADR-033 §5.2; capture-only, R-4).
    Column("first_name", String(100), nullable=False),
    Column("last_name", String(100), nullable=False),
    Column("email", String(255), nullable=True),
    Column("phone", String(50), nullable=True),
    Column("guardian_name", String(150), nullable=True),
    Column("guardian_phone", String(50), nullable=True),
    # Reference identity (ADR-033 §9) — FK anchors, NOT NULL (R-2).
    Column("program_id", String(36), nullable=False),
    Column("level_id", String(36), nullable=False),
    Column("student_id", String(36), nullable=True),
    Column("status", admission_status_type, nullable=False),
    # ConcurrencyToken (ADR-028 P4).
    Column("version", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)