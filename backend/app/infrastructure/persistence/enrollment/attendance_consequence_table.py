"""AttendanceConsequence persistence table — I-003.

Additive table definition for the ``attendance_consequences`` table within
the Enrollment BC boundary. Follows the lesson_entitlement_table pattern
(separate MetaData instance for the enrollment-persistence layer).

One row per attendance record per tenant. Scoped to enrollment_id for
common query patterns.
"""

from sqlalchemy import (
    Column,
    DateTime,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
    func,
)

metadata = MetaData()

attendance_consequence_table = Table(
    "attendance_consequences",
    metadata,
    Column("id", String(36), primary_key=True),
    # Tenant-by-construction (ADR-027): tenant_id NOT NULL on every row.
    Column("tenant_id", String(36), nullable=False),
    # I-003: identity of the attendance record (producer-side).
    Column("attendance_id", String(36), nullable=False),
    # I-003: FK correlation to enrollment (same as LessonEntitlement).
    Column("enrollment_id", String(36), nullable=False),
    # I-003: FK correlation to session (from event).
    Column("session_id", String(36), nullable=False),
    # I-003: last status applied by consumer (PRESENT/LATE/EXCUSED/ABSENT).
    Column("last_applied_status", String(20), nullable=False),
    # I-003: last attendance revision processed (for stale-fact rejection).
    Column("last_version", Integer, nullable=False),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    # One consequence per attendance record per tenant.
    UniqueConstraint(
        "tenant_id",
        "attendance_id",
        name="uq_attendance_consequences_tenant_attendance",
    ),
    Index(
        "ix_attendance_consequences_tenant_id",
        "tenant_id",
    ),
    Index(
        "ix_attendance_consequences_enrollment_id",
        "enrollment_id",
    ),
)
