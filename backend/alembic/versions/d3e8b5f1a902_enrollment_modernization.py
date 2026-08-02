"""Enrollment modernization (BCMP-002, ADR-029)

Revision ID: d3e8b5f1a902
Revises: 9c4a7e2f6b10
Create Date: 2026-08-02 12:00:00.000000

Additive-only schema changes ratified by ADR-029 §9:
  * enrollments: + tenant_id (mirror of school_id, ADR-027 1:1), + version
    (ConcurrencyToken DEFAULT 1), + level_code/level_name (denormalized
    display copies), + ix_enrollments_tenant_id, + partial unique index
    (tenant_id, student_id, subject_id) WHERE status NOT IN (terminal) —
    open-enrollment invariant (ADR-029 §6.5).
  * enrollmentstatus enum (PG native): + 'PENDING', 'PROMOTED',
    'WITHDRAWN', 'FAILED' (additive members; the type uses the enum NAMES,
    e.g. 'ACTIVE', consistent with the legacy type labels — legacy readers
    keep working).
  * enrollment_group_assignments: + tenant_id (backfilled via enrollment),
    + ix_ega_tenant_id.

No drops, no renames, no rewrites. Downgrade drops the additive columns and
indexes; the enum members are retained (PG < 16 cannot DROP VALUE; additive
members are inert) — documented limitation.
"""

from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "d3e8b5f1a902"
down_revision: Union[str, Sequence[str], None] = "9c4a7e2f6b10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TERMINAL = (
    "'COMPLETED', 'CANCELLED', 'TRANSFERRED', 'GRADUATED', "
    "'PROMOTED', 'WITHDRAWN', 'FAILED'"
)


def _is_postgresql() -> bool:
    return context.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    """Apply additive enrollment modernization (ADR-029 §9)."""
    if _is_postgresql():
        # PG 12+: ADD VALUE cannot be used (even in index predicates) later
        # in the same transaction — commit the enum extension first.
        with op.get_context().autocommit_block():
            for value in ("PENDING", "PROMOTED", "WITHDRAWN", "FAILED"):
                op.execute(
                    f"ALTER TYPE enrollmentstatus ADD VALUE IF NOT EXISTS '{value}'"
                )

    op.add_column(
        "enrollments",
        sa.Column("tenant_id", sa.String(length=36), nullable=False, server_default=""),
    )
    op.execute("UPDATE enrollments SET tenant_id = school_id WHERE tenant_id = ''")
    op.add_column(
        "enrollments",
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column(
        "enrollments",
        sa.Column("level_code", sa.String(length=20), nullable=False, server_default=""),
    )
    op.add_column(
        "enrollments",
        sa.Column("level_name", sa.String(length=255), nullable=False, server_default=""),
    )
    op.create_index("ix_enrollments_tenant_id", "enrollments", ["tenant_id"], unique=False)
    op.create_index(
        "uq_enrollments_open_student_subject",
        "enrollments",
        ["tenant_id", "student_id", "subject_id"],
        unique=True,
        postgresql_where=sa.text(f"status NOT IN ({_TERMINAL})"),
        sqlite_where=sa.text(f"status NOT IN ({_TERMINAL})"),
    )

    op.add_column(
        "enrollment_group_assignments",
        sa.Column("tenant_id", sa.String(length=36), nullable=False, server_default=""),
    )
    op.execute(
        "UPDATE enrollment_group_assignments SET tenant_id = "
        "(SELECT enrollments.tenant_id FROM enrollments "
        "WHERE enrollments.id = enrollment_group_assignments.enrollment_id) "
        "WHERE tenant_id = ''"
    )
    op.create_index(
        "ix_ega_tenant_id", "enrollment_group_assignments", ["tenant_id"], unique=False
    )


def downgrade() -> None:
    """Revert additive changes (enum members retained — PG limitation)."""
    op.drop_index("ix_ega_tenant_id", table_name="enrollment_group_assignments")
    op.drop_column("enrollment_group_assignments", "tenant_id")

    op.drop_index("uq_enrollments_open_student_subject", table_name="enrollments")
    op.drop_index("ix_enrollments_tenant_id", table_name="enrollments")
    op.drop_column("enrollments", "level_name")
    op.drop_column("enrollments", "level_code")
    op.drop_column("enrollments", "version")
    op.drop_column("enrollments", "tenant_id")
