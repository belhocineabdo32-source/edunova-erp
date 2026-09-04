"""MAS Academic Content Knowledge Base — tenant-scoped tables (foundation).

Ten additive, tenant-scoped tables following the Books-domain column
conventions (school_id + tenant_id parity, String(36) ids, timezone-aware
datetimes, optimistic version). Every tenant-owned content record carries the
full provenance block (source_type/name/publisher/edition/reference/url/
retrieved_at/confidence/owner_supplied) — owner-supplied content is
identified as such.

Reuses ``book_source_books`` as the single physical-book catalog (no second
book catalog). The new ``academic_book_level`` mapping lets ONE physical book
serve many MAS Levels without duplication.
"""
from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    UniqueConstraint,
)

metadata = MetaData()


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


def _provenance() -> list[Column]:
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


def _content(
    table: Table, *specific: Column, constraints: list | None = None,
    with_provenance: bool = True,
) -> Table:
    cols = _core() + list(specific) + _audit()
    if with_provenance:
        cols += _provenance()
    for c in cols:
        table.append_column(c)
    if constraints:
        for cons in constraints:
            table.append_constraint(cons)
    return table


academic_mas_level_table = _content(
    Table("academic_mas_level", metadata),
    Column("mas_level_number", Integer, nullable=False),
    Column("code", String(20), nullable=False),
    Column("name", String(100), nullable=False),
    Column("status", String(20), nullable=False),
    constraints=[
        UniqueConstraint("tenant_id", "mas_level_number", name="uq_mas_level_per_tenant"),
        UniqueConstraint("tenant_id", "code", name="uq_mas_level_code_per_tenant"),
    ],
)

age_group_table = _content(
    Table("academic_age_group", metadata),
    Column("mas_level_id", String(36), ForeignKey("academic_mas_level.id"), nullable=False),
    Column("recommended_age_min", Integer, nullable=True),
    Column("recommended_age_max", Integer, nullable=True),
    Column("source_target_audience", String(200), nullable=True),
    Column("status", String(20), nullable=False),
    constraints=[
        UniqueConstraint("tenant_id", "mas_level_id", name="uq_age_group_per_mas_level"),
    ],
)

book_level_mapping_table = _content(
    Table("academic_book_level", metadata),
    Column("source_book_id", String(36), ForeignKey("book_source_books.id"), nullable=False),
    Column("mas_level_id", String(36), ForeignKey("academic_mas_level.id"), nullable=False),
    Column("series", String(30), nullable=False),
    Column("subject_token", String(4), nullable=True),
    Column("unit_start", Integer, nullable=True),
    Column("unit_end", Integer, nullable=True),
    Column("half", String(10), nullable=True),
    Column("display_order", Integer, nullable=False),
    Column("status", String(20), nullable=False),
    constraints=[
        UniqueConstraint(
            "tenant_id", "source_book_id", "mas_level_id", "half",
            name="uq_book_level_mapping",
        ),
    ],
)

academic_unit_table = _content(
    Table("academic_unit", metadata),
    Column("source_book_id", String(36), ForeignKey("book_source_books.id"), nullable=False),
    Column("unit_number", Integer, nullable=False),
    Column("code", String(20), nullable=False),
    Column("title", String(200), nullable=True),
    Column("display_order", Integer, nullable=False),
    Column("status", String(20), nullable=False),
    constraints=[
        UniqueConstraint(
            "tenant_id", "source_book_id", "unit_number",
            name="uq_unit_per_book",
        ),
    ],
)

academic_lesson_table = _content(
    Table("academic_lesson", metadata),
    Column("unit_id", String(36), ForeignKey("academic_unit.id"), nullable=False),
    Column("lesson_number", Integer, nullable=False),
    Column("code", String(20), nullable=False),
    Column("title", String(200), nullable=True),
    Column("lesson_type", String(50), nullable=False),
    Column("display_order", Integer, nullable=False),
    Column("status", String(20), nullable=False),
    constraints=[
        UniqueConstraint(
            "tenant_id", "unit_id", "lesson_number", name="uq_lesson_per_unit",
        ),
    ],
)

academic_skill_table = _content(
    Table("academic_skill", metadata),
    Column("code", String(30), nullable=False),
    Column("name", String(100), nullable=False),
    Column("subject_token", String(4), nullable=False),
    Column("description", String(255), nullable=True),
    Column("status", String(20), nullable=False),
    constraints=[
        UniqueConstraint(
            "tenant_id", "subject_token", "code", name="uq_skill_per_subject",
        ),
    ],
)

learning_objective_table = _content(
    Table("academic_learning_objective", metadata),
    Column("unit_id", String(36), ForeignKey("academic_unit.id"), nullable=True),
    Column("lesson_id", String(36), ForeignKey("academic_lesson.id"), nullable=True),
    Column("skill_id", String(36), ForeignKey("academic_skill.id"), nullable=True),
    Column("description", String(500), nullable=True),
    Column("status", String(20), nullable=False),
)

assessment_section_table = _content(
    Table("academic_assessment_section", metadata),
    Column("series", String(30), nullable=False),
    Column("section_code", String(30), nullable=False),
    Column("label", String(100), nullable=False),
    Column("max_score", Numeric(6, 2), nullable=False),
    Column("display_order", Integer, nullable=False),
    Column("status", String(20), nullable=False),
    constraints=[
        UniqueConstraint(
            "tenant_id", "series", "section_code", name="uq_assessment_section_per_series",
        ),
    ],
)

academic_assessment_plan_table = _content(
    Table("academic_assessment_plan", metadata),
    Column("name", String(100), nullable=False),
    Column("test_type", String(30), nullable=False),
    Column("series", String(30), nullable=True),
    Column("max_total_score", Numeric(6, 2), nullable=True),
    Column("status", String(20), nullable=False),
)

academic_assessment_mapping_table = _content(
    Table("academic_assessment_mapping", metadata),
    Column("plan_id", String(36), ForeignKey("academic_assessment_plan.id"), nullable=False),
    Column("section_id", String(36), ForeignKey("academic_assessment_section.id"), nullable=False),
    Column("display_order", Integer, nullable=False),
    constraints=[
        UniqueConstraint(
            "tenant_id", "plan_id", "section_id", name="uq_plan_section",
        ),
    ],
    with_provenance=False,
)
