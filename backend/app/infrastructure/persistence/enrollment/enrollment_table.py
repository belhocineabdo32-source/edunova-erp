from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
)

from app.models.enrollment import EnrollmentStatus

metadata = MetaData()

# Production-shape enrollment table (ADR-029 §9 — additive alignment with the
# legacy-created `enrollments` table; the DDD layer now writes the real table).
# Column naming follows production (current_group_id); the mapper translates
# to/from the aggregate (group_id). Storage status vocabulary is the enum
# NAME tokens (e.g. 'PENDING', 'ACTIVE' — verified against the live PG type
# labels; see enrollment_mapper) so legacy consumers (attendance BC) keep
# reading shared states.
enrollment_table = Table(
    "enrollments",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("school_id", String(36), nullable=False, default=""),
    Column("tenant_id", String(36), nullable=False, default=""),
    Column("student_id", String(36), nullable=False, default=""),
    Column("subject_id", String(36), nullable=False, default=""),
    # D2 optional academic depth (migration d2a1b2c3d4e5): Program/Level are
    # NULL when the real structure does not use them. Empty strings are not
    # used as placeholders.
    Column("program_id", String(36), nullable=True),
    Column("level_id", String(36), nullable=True),
    Column("current_group_id", String(36), nullable=True),
    Column("level_code", String(20), nullable=False, default=""),
    Column("level_name", String(255), nullable=False, default=""),
    # RATIFIED identifier system (migration m8d3e5f7a9b1):
    # ENR-YYYY-NNNNNN — nullable for historical rows; unique per school.
    Column("enrollment_number", String(25), nullable=True),
    Column("status", Enum(EnrollmentStatus, name="enrollmentstatus"), nullable=False, default="DRAFT"),
    Column("version", Integer, nullable=False, default=1),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column("created_by", String(36), nullable=True),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    ),
    Column("updated_by", String(36), nullable=True),
    Index("ix_enrollments_tenant_id", "tenant_id"),
    # Inlined for the sqlite test schema; PG carries the named constraint
    # created by migration m8d3e5f7a9b1.
    UniqueConstraint(
        "school_id",
        "enrollment_number",
        name="uq_enrollments_school_id_enrollment_number",
    ),
)

# Group-assignment history (ADR-029 §6.6) — same table as the legacy stack.
assignment_table = Table(
    "enrollment_group_assignments",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("enrollment_id", String(36), nullable=False, default=""),
    Column("group_id", String(36), nullable=False, default=""),
    Column("assigned_at", DateTime(timezone=True), nullable=False),
    Column("ended_at", DateTime(timezone=True), nullable=True),
    Column("tenant_id", String(36), nullable=False, default=""),
    Index("ix_ega_tenant_id", "tenant_id"),
)
