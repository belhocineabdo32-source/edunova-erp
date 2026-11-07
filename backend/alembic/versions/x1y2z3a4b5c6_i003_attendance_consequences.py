"""I-003 — Additive attendance_consequences table.

Additive and non-destructive. One new table for Enrollment BC's
Attendance Consequence tracking (I-003 Attendance → Enrollment integration).

  ``attendance_consequences`` — per-attendance-record reconciliation state
  within the Enrollment BC. Tracks what the Enrollment BC has applied for
  each individual attendance record.

ADR-028 precedent: additive only. No existing table, column, type,
constraint, or row is touched.

WHY THIS REVISION EXISTS.

I-003 establishes the Attendance → Enrollment integration. This migration
creates the persistence foundation for AttendanceConsequence within the
Enrollment BC boundary. Each attendance record gets its own reconciliation
state, enabling per-record stale-fact rejection, multi-session
independence, and out-of-order fact handling.
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "x1y2z3a4b5c6"
down_revision = "w1a2b3c4d5e6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "attendance_consequences",
        sa.Column("id", sa.String(36), primary_key=True),
        # Tenant-by-construction (ADR-027): tenant_id NOT NULL on every row.
        sa.Column("tenant_id", sa.String(36), nullable=False),
        # I-003: identity of the attendance record (producer-side).
        sa.Column("attendance_id", sa.String(36), nullable=False),
        # I-003: FK correlation to enrollment (same as LessonEntitlement).
        sa.Column("enrollment_id", sa.String(36), nullable=False),
        # I-003: FK correlation to session (from event).
        sa.Column("session_id", sa.String(36), nullable=False),
        # I-003: last status applied by consumer.
        sa.Column("last_applied_status", sa.String(20), nullable=False),
        # I-003: last attendance revision processed.
        sa.Column("last_version", sa.Integer, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        # Indexes for common query patterns.
        sa.Index(
            "ix_attendance_consequences_tenant_id",
            "tenant_id",
        ),
        sa.Index(
            "ix_attendance_consequences_enrollment_id",
            "enrollment_id",
        ),
        # One consequence per attendance record per tenant.
        sa.UniqueConstraint(
            "tenant_id",
            "attendance_id",
            name="uq_attendance_consequences_tenant_attendance",
        ),
    )


def downgrade() -> None:
    op.drop_table("attendance_consequences")
