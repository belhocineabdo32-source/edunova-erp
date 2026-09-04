"""EDUNOVA Teacher Assignment Core (RATIFIED 2026-08-20) — greenfield tables.

Creates two tenant-owned, additive tables (mirroring the assessment greenfield
convention: ``tenant_id`` only, reference columns are app-layer-validated FK
anchors, PgEnum ``create_type=False`` compiles to VARCHAR on SQLite):

* ``teacher_subject_capability``   — R1: whether a teacher is academically
  capable/authorized to teach a Subject (effective-interval, historical).
* ``group_teacher_assignment``     — R2/R3/R4: canonical Teacher->Group
  planning/assignment (roles PRIMARY/CO_TEACHER/SUBSTITUTE, effective
  intervals, historical).

No Books/Finance/Attendance/Assessment/FNF/other module is touched.
"""

import sqlalchemy as sa
from alembic import op

revision = "q1b2c3d4e5f6"
down_revision = "o7a5f3d1c9e2"  # current head (admission subject)
branch_labels = None
depends_on = None

assignment_role = sa.Enum(
    "PRIMARY", "CO_TEACHER", "SUBSTITUTE",
    name="assignmentrole",
    create_type=False,
)

capability_status = sa.Enum(
    "ACTIVE", "INACTIVE",
    name="capabilitystatus",
    create_type=False,
)


def _create_capability_table() -> None:
    op.create_table(
        "teacher_subject_capability",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("teacher_id", sa.String(length=36), nullable=False),
        sa.Column("subject_id", sa.String(length=36), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column("status", capability_status, nullable=False,
                  server_default=sa.text("'ACTIVE'")),
        sa.Column("verified_by", sa.String(length=100), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False,
                  server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_teacher_subject_capability_tenant",
        "teacher_subject_capability",
        ["tenant_id", "teacher_id", "subject_id"],
        unique=False,
    )


def _create_assignment_table() -> None:
    op.create_table(
        "group_teacher_assignment",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("group_id", sa.String(length=36), nullable=False),
        sa.Column("teacher_id", sa.String(length=36), nullable=False),
        sa.Column("role", assignment_role, nullable=False,
                  server_default=sa.text("'PRIMARY'")),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False,
                  server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_group_teacher_assignment_tenant",
        "group_teacher_assignment",
        ["tenant_id", "group_id", "teacher_id"],
        unique=False,
    )


def upgrade() -> None:
    _create_capability_table()
    _create_assignment_table()


def downgrade() -> None:
    op.drop_index(
        "ix_group_teacher_assignment_tenant",
        table_name="group_teacher_assignment",
    )
    op.drop_table("group_teacher_assignment")
    op.drop_index(
        "ix_teacher_subject_capability_tenant",
        table_name="teacher_subject_capability",
    )
    op.drop_table("teacher_subject_capability")
