"""GO — EXECUTE — Student Identity & Registration Arabic Name Fields.

Additive, reversible extension to the canonical ``students`` table
(RATIFIED 2026-08-20, GO — EXECUTE — Student Identity & Registration
Arabic Name Fields).

Adds two independent, NULLABLE Arabic identity columns to ``students``:
* ``first_name_ar`` — Arabic given name (الاسم بالعربية)
* ``last_name_ar``  — Arabic surname   (اللقب بالعربية)

Contract (act-critical):
* These columns are NOT derived from / transliterated out of the existing
  Latin ``first_name`` / ``last_name``. They are accepted as Unicode only.
* Existing Latin fields are unchanged; existing student rows keep NULL in
  the new columns (no value is rewritten, no Latin->Arabic inference).
* A missing Arabic name is an explicit NULL (never auto-generated).
* Government School Year stays separate from MAS Level; Academic Year
  stays separate from Government School Year.

No change to any other table, no data rewrite, no student/enrollment/
group/teacher/attendance/finance/assessment-result change.

Reversible: downgrade drops the two columns.
"""
from __future__ import annotations

from alembic import op
from sqlalchemy import String, Column

revision = "d4e5f6a7b8c9"
down_revision = "c3d4e5f6a7b8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "students",
        Column("first_name_ar", String(100), nullable=True),
    )
    op.add_column(
        "students",
        Column("last_name_ar", String(100), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("students", "last_name_ar")
    op.drop_column("students", "first_name_ar")
