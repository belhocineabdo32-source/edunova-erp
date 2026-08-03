from __future__ import annotations

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ENUM as PgEnum

# ADR-032 §4.2 — production-anchored core table (live `attendance_records`
# shape verified in BCMP-005 Discovery §2.1 + additive version/tenant_id from
# migration 7b1e5d9c2a83). FKs live in PG (migration ff5db1e83255); core table
# mirrors shapes only (BCMP-002/003/004 precedent). Status maps to the PG
# enum ``attendancestatus`` (name-tokens PRESENT/LATE/ABSENT/EXCUSED,
# ``create_type=False`` — the type already exists in production; sqlite
# compiles to VARCHAR(7)). ADR-032 §8: no enum changes.
metadata = MetaData()

attendance_status_type = PgEnum(
    "PRESENT", "LATE", "ABSENT", "EXCUSED",
    name="attendancestatus",
    create_type=False,
)

attendance_record_table = Table(
    "attendance_records",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("school_id", String(36), nullable=False),
    Column("enrollment_id", String(36), nullable=False),
    Column("session_id", String(36), nullable=False),
    Column("status", attendance_status_type, nullable=False),
    Column("notes", String(500), nullable=True),
    Column("recorded_at", DateTime, nullable=False),
    # BCMP-005 additive (ADR-032 §8): tenant mirror + ConcurrencyToken.
    Column("tenant_id", String(36), nullable=False),
    Column("version", Integer, nullable=False),
    UniqueConstraint(
        "enrollment_id", "session_id", name="uq_attendance_per_enrollment_session"
    ),
)
