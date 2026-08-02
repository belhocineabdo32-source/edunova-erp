"""Teaching lessons table (BCMP-001, greenfield)

Revision ID: 9c4a7e2f6b10
Revises: b7e5c2a94d31
Create Date: 2026-08-02 00:00:00.000000

BCMP-001 (revised — Amendment A1 to ADR-028): the Teaching bounded context
(lessons) becomes the first modernized BC. Greenfield table — no legacy
counterpart, additive-only. Follows ADR-028 §9: every DDD table carries
``tenant_id`` (mirror of ADR-027; tenant = school, 1:1 values), ``version``
(ConcurrencyToken), and audit timestamps.

Rollback (downgrade): DROP TABLE lessons — fully reversible; the API is
feature-flagged by router registration in ``app/main.py``.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "9c4a7e2f6b10"
down_revision: Union[str, Sequence[str], None] = "b7e5c2a94d31"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the lessons table (DDD Teaching BC)."""
    op.create_table(
        "lessons",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(length=36),
            nullable=False,
            comment="ADR-027 tenant = school_id (1:1, same values)",
        ),
        sa.Column("group_id", sa.String(length=36), nullable=False),
        sa.Column("lesson_number", sa.Integer(), nullable=False),
        sa.Column("unit_number", sa.Integer(), nullable=True),
        sa.Column("level_code", sa.String(length=20), nullable=False, server_default=""),
        sa.Column("program_code", sa.String(length=20), nullable=False, server_default=""),
        sa.Column("teacher_id", sa.String(length=36), nullable=False, server_default=""),
        sa.Column("teacher_name", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("topic", sa.String(length=255), nullable=True),
        sa.Column("materials_covered", sa.String(length=500), nullable=True),
        sa.Column("teacher_notes", sa.String(length=1000), nullable=True),
        sa.Column("substitute_teacher_id", sa.String(length=36), nullable=True),
        sa.Column("substitute_teacher_name", sa.String(length=255), nullable=True),
        sa.Column("postponement_reason", sa.String(length=500), nullable=True),
        sa.Column("cancellation_reason", sa.String(length=500), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="SCHEDULED"),
        sa.Column("unit_last_lesson_number", sa.Integer(), nullable=True),
        sa.Column("level_last_lesson_number", sa.Integer(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    # Tenant isolation (ID-008A F4 pattern) + list-query paths.
    op.create_index(op.f("ix_lessons_tenant_id"), "lessons", ["tenant_id"], unique=False)
    op.create_index(op.f("ix_lessons_group_id"), "lessons", ["group_id"], unique=False)
    op.create_index(op.f("ix_lessons_teacher_id"), "lessons", ["teacher_id"], unique=False)


def downgrade() -> None:
    """Drop the lessons table (rollback path, verified)."""
    op.drop_index(op.f("ix_lessons_teacher_id"), table_name="lessons")
    op.drop_index(op.f("ix_lessons_group_id"), table_name="lessons")
    op.drop_index(op.f("ix_lessons_tenant_id"), table_name="lessons")
    op.drop_table("lessons")
