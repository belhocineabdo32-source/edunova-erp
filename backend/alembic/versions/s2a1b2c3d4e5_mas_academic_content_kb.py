"""EDUNOVA MAS Academic Content Knowledge Base — foundation tables (RATIFIED 2026-08-20).

Additive, tenant-scoped foundation for the MAS Academic Content KB. Ten new
tables only — no schema change to any existing table, no data rewrite, no
student/enrollment/group/teacher/attendance/finance/assessment-result change.

Reuses ``book_source_books`` as the single physical-book catalog (no second
book catalog). ``academic_book_level`` lets ONE physical book serve many MAS
Levels without duplication. Every tenant-owned content record carries a full
provenance block; owner-supplied content is identified as such.

Reversible: downgrade drops the ten tables in FK-safe order.
"""
from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)

from alembic import op

revision = "s2a1b2c3d4e5"
down_revision = "r1f3a5b7c9d2"
branch_labels = None
depends_on = None


def _core() -> list[Column]:
    return [
        Column("id", String(36), primary_key=True),
        Column("school_id", String(36), nullable=False),
        Column("tenant_id", String(36), nullable=False),
    ]


def _audit() -> list[Column]:
    return [
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("created_by", String(36), nullable=True),
        Column("updated_at", DateTime(timezone=True), nullable=False),
        Column("updated_by", String(36), nullable=True),
        Column("version", Integer, nullable=False),
    ]


def _prov() -> list[Column]:
    return [
        Column("source_type", String(50), nullable=True),
        Column("source_name", String(200), nullable=True),
        Column("publisher", String(200), nullable=True),
        Column("edition", String(100), nullable=True),
        Column("source_reference", String(200), nullable=True),
        Column("source_url", String(500), nullable=True),
        Column("retrieved_at", Date, nullable=True),
        Column("confidence", String(20), nullable=False),
        Column("owner_supplied", Boolean, nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "academic_mas_level",
        *_core(),
        Column("mas_level_number", Integer, nullable=False),
        Column("code", String(20), nullable=False),
        Column("name", String(100), nullable=False),
        Column("status", String(20), nullable=False),
        *_audit(),
        *_prov(),
        UniqueConstraint("tenant_id", "mas_level_number", name="uq_mas_level_per_tenant"),
        UniqueConstraint("tenant_id", "code", name="uq_mas_level_code_per_tenant"),
    )
    op.create_table(
        "academic_age_group",
        *_core(),
        Column("mas_level_id", String(36), ForeignKey("academic_mas_level.id"), nullable=False),
        Column("recommended_age_min", Integer, nullable=True),
        Column("recommended_age_max", Integer, nullable=True),
        Column("source_target_audience", String(200), nullable=True),
        Column("status", String(20), nullable=False),
        *_audit(),
        *_prov(),
        UniqueConstraint("tenant_id", "mas_level_id", name="uq_age_group_per_mas_level"),
    )
    op.create_table(
        "academic_book_level",
        *_core(),
        Column("source_book_id", String(36), ForeignKey("book_source_books.id"), nullable=False),
        Column("mas_level_id", String(36), ForeignKey("academic_mas_level.id"), nullable=False),
        Column("series", String(30), nullable=False),
        Column("subject_token", String(4), nullable=True),
        Column("unit_start", Integer, nullable=True),
        Column("unit_end", Integer, nullable=True),
        Column("half", String(10), nullable=True),
        Column("display_order", Integer, nullable=False),
        Column("status", String(20), nullable=False),
        *_audit(),
        *_prov(),
        UniqueConstraint(
            "tenant_id", "source_book_id", "mas_level_id", "half",
            name="uq_book_level_mapping",
        ),
    )
    op.create_table(
        "academic_unit",
        *_core(),
        Column("source_book_id", String(36), ForeignKey("book_source_books.id"), nullable=False),
        Column("unit_number", Integer, nullable=False),
        Column("code", String(20), nullable=False),
        Column("title", String(200), nullable=True),
        Column("display_order", Integer, nullable=False),
        Column("status", String(20), nullable=False),
        *_audit(),
        *_prov(),
        UniqueConstraint("tenant_id", "source_book_id", "unit_number", name="uq_unit_per_book"),
    )
    op.create_table(
        "academic_lesson",
        *_core(),
        Column("unit_id", String(36), ForeignKey("academic_unit.id"), nullable=False),
        Column("lesson_number", Integer, nullable=False),
        Column("code", String(20), nullable=False),
        Column("title", String(200), nullable=True),
        Column("lesson_type", String(50), nullable=False),
        Column("display_order", Integer, nullable=False),
        Column("status", String(20), nullable=False),
        *_audit(),
        *_prov(),
        UniqueConstraint("tenant_id", "unit_id", "lesson_number", name="uq_lesson_per_unit"),
    )
    op.create_table(
        "academic_skill",
        *_core(),
        Column("code", String(30), nullable=False),
        Column("name", String(100), nullable=False),
        Column("subject_token", String(4), nullable=False),
        Column("description", String(255), nullable=True),
        Column("status", String(20), nullable=False),
        *_audit(),
        *_prov(),
        UniqueConstraint("tenant_id", "subject_token", "code", name="uq_skill_per_subject"),
    )
    op.create_table(
        "academic_learning_objective",
        *_core(),
        Column("unit_id", String(36), ForeignKey("academic_unit.id"), nullable=True),
        Column("lesson_id", String(36), ForeignKey("academic_lesson.id"), nullable=True),
        Column("skill_id", String(36), ForeignKey("academic_skill.id"), nullable=True),
        Column("description", String(500), nullable=True),
        Column("status", String(20), nullable=False),
        *_audit(),
        *_prov(),
    )
    op.create_table(
        "academic_assessment_section",
        *_core(),
        Column("series", String(30), nullable=False),
        Column("section_code", String(30), nullable=False),
        Column("label", String(100), nullable=False),
        Column("max_score", Numeric(6, 2), nullable=False),
        Column("display_order", Integer, nullable=False),
        Column("status", String(20), nullable=False),
        *_audit(),
        *_prov(),
        UniqueConstraint(
            "tenant_id", "series", "section_code", name="uq_assessment_section_per_series",
        ),
    )
    op.create_table(
        "academic_assessment_plan",
        *_core(),
        Column("name", String(100), nullable=False),
        Column("test_type", String(30), nullable=False),
        Column("series", String(30), nullable=True),
        Column("max_total_score", Numeric(6, 2), nullable=True),
        Column("status", String(20), nullable=False),
        *_audit(),
        *_prov(),
    )
    op.create_table(
        "academic_assessment_mapping",
        *_core(),
        Column("plan_id", String(36), ForeignKey("academic_assessment_plan.id"), nullable=False),
        Column("section_id", String(36), ForeignKey("academic_assessment_section.id"), nullable=False),
        Column("display_order", Integer, nullable=False),
        *_audit(),
        UniqueConstraint("tenant_id", "plan_id", "section_id", name="uq_plan_section"),
    )


def downgrade() -> None:
    op.drop_table("academic_assessment_mapping")
    op.drop_table("academic_learning_objective")
    op.drop_table("academic_lesson")
    op.drop_table("academic_unit")
    op.drop_table("academic_skill")
    op.drop_table("academic_assessment_section")
    op.drop_table("academic_book_level")
    op.drop_table("academic_age_group")
    op.drop_table("academic_mas_level")
    op.drop_table("academic_assessment_plan")
