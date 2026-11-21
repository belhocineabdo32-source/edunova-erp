"""Lesson Entitlement persistence table — ADR-046 (RATIFIED), I-002.

Additive table definition for the ``lesson_entitlements`` table within
the Enrollment BC boundary. Follows the finance_tables / enrollment_table
metadata pattern (separate MetaData instance for the enrollment-persistence
layer).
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

lesson_entitlement_table = Table(
    "lesson_entitlements",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    # SD-013 / SD-014 — entitlement scoped to subject enrollment.
    Column("enrollment_id", String(36), nullable=False),
    # ADR-047 R-1 — total lesson count from Group configuration input.
    Column("total_lessons", Integer, nullable=False),
    # Consumed count — initially 0; Attendance consumption deferred.
    Column("consumed_lessons", Integer, nullable=False, default=0, server_default="0"),
    # Optimistic concurrency (ADR-029 §9 precedent).
    Column("version", Integer, nullable=False, default=1, server_default="1"),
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
    # SD-013 / SD-014 — at most one entitlement per enrollment.
    UniqueConstraint(
        "enrollment_id",
        name="uq_lesson_entitlements_enrollment_id",
    ),
    Index(
        "ix_lesson_entitlements_tenant_id",
        "tenant_id",
    ),
    Index(
        "ix_lesson_entitlements_enrollment_id",
        "enrollment_id",
    ),
)
