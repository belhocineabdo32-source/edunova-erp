"""EDUNOVA MAS Academic Content KB V3 — book resource classification + CEFR.

Additive, reversible extension to the Books domain ``book_source_books`` catalog
(RATIFIED 2026-08-20, GO — EXECUTE — MAS ACADEMIC CONTENT INGESTION V3).

Adds two nullable columns to ``book_source_books``:
* ``resource_type`` — MAIN_COURSE_BOOK / WORKBOOK / GRAMMAR_BOOK /
  SUPPLEMENTARY_BOOK / ASSESSMENT_RESOURCE. Grammar Friends is classified as a
  GRAMMAR_BOOK (kept distinct from Family and Friends).
* ``cefr`` — granular CEFR label where the source series carries one (e.g.
  Imagine 1->A1.1, 2->A1.2, 3->A2.1, 4->A2.2). Not generalized to other series.

No change to any KB table, no data rewrite, no student/enrollment/group/
teacher/attendance/finance/assessment-result change.

Reversible: downgrade drops the two columns.
"""
from __future__ import annotations

from alembic import op
from sqlalchemy import String, Column

revision = "c3d4e5f6a7b8"
down_revision = "s2a1b2c3d4e5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "book_source_books",
        Column("resource_type", String(30), nullable=True),
    )
    op.add_column(
        "book_source_books",
        Column("cefr", String(10), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("book_source_books", "cefr")
    op.drop_column("book_source_books", "resource_type")
