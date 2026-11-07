"""I-002 — Additive lesson_entitlements table.

Additive and non-destructive. One new table for Enrollment BC's
Lesson Entitlement ownership (ADR-046 RATIFIED, ADR-047 RATIFIED).

  ``lesson_entitlements`` — per-enrollment lesson entitlement with
  session count (SD-013, SD-014: scoped to subject enrollment).

ADR-028 precedent: additive only. No existing table, column, type,
constraint, or row is touched.

WHY THIS REVISION EXISTS.

ADR-046 has been ratified: Enrollment BC owns Lesson Entitlement.
ADR-047 has been ratified: SD-026-A/B/C approved — standard paid
entitlement path with Group configuration input as session count source.

I-002 establishes the Finance → Enrollment integration. This migration
creates the persistence foundation for Lesson Entitlement within the
Enrollment BC boundary.
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "w1a2b3c4d5e6"
down_revision = "v5e6f7a8b9c0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lesson_entitlements",
        sa.Column("id", sa.String(36), primary_key=True),
        # Tenant-by-construction (ADR-027): tenant_id NOT NULL on every row.
        sa.Column("tenant_id", sa.String(36), nullable=False),
        # SD-013 / SD-014 — entitlement scoped to subject enrollment.
        # Reference-only FK identity anchor (ADR-035 §6 precedent).
        sa.Column("enrollment_id", sa.String(36), nullable=False),
        # ADR-047 R-1 — total lesson count from Group configuration input.
        sa.Column("total_lessons", sa.Integer, nullable=False),
        # Consumed count — initially 0; Attendance consumption deferred.
        sa.Column("consumed_lessons", sa.Integer, nullable=False, server_default="0"),
        # Optimistic concurrency (ADR-029 §9 precedent).
        sa.Column("version", sa.Integer, nullable=False, server_default="1"),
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
        sa.Index("ix_lesson_entitlements_tenant_id", "tenant_id"),
        sa.Index("ix_lesson_entitlements_enrollment_id", "enrollment_id"),
        # SD-013 / SD-014 — at most one entitlement per enrollment.
        sa.UniqueConstraint(
            "enrollment_id",
            name="uq_lesson_entitlements_enrollment_id",
        ),
    )


def downgrade() -> None:
    op.drop_table("lesson_entitlements")
