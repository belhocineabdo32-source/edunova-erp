from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
)

metadata = MetaData()

assessment_table = Table(
    "assessments",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("assessment_type", String(20), nullable=False),
    Column("program_id", String(36), nullable=False),
    Column("level_id", String(36), nullable=False),
    Column("group_id", String(36), nullable=True),
    Column("unit_number", Integer, nullable=True),
    Column("status", String(20), nullable=False, default="SCHEDULED"),
    Column("scheduled_date", String(50), nullable=True),
    Column(
        "completed_date", DateTime(timezone=True), nullable=True
    ),
    Column(
        "published_date", DateTime(timezone=True), nullable=True
    ),
    Column("version", Integer, nullable=False, default=1),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    ),
)

assessment_result_table = Table(
    "assessment_results",
    metadata,
    Column("id", String(36), primary_key=True),
    Column(
        "assessment_id",
        String(36),
        ForeignKey("assessments.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("student_id", String(36), nullable=False),
    Column("overall_score", Numeric(6, 2), nullable=True),
    Column("overall_grade", String(2), nullable=True),
    Column("pass_fail", String(5), nullable=True),
    Column("teacher_recommendation", Text, nullable=True),
    Column("teacher_comments", Text, nullable=True),
    Column("recorded_by", String(100), nullable=True),
    Column("recorded_at", DateTime(timezone=True), nullable=True),
)

skill_result_table = Table(
    "skill_results",
    metadata,
    Column("id", String(36), primary_key=True),
    Column(
        "result_id",
        String(36),
        ForeignKey("assessment_results.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("skill", String(50), nullable=False),
    Column("score", Numeric(6, 2), nullable=True),
    Column("grade", String(2), nullable=True),
    Column("pass_fail", String(5), nullable=True),
    Column("comments", Text, nullable=True),
)

assessment_note_table = Table(
    "assessment_notes",
    metadata,
    Column("id", String(36), primary_key=True),
    Column(
        "assessment_id",
        String(36),
        ForeignKey("assessments.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("author", String(100), nullable=False),
    Column("content", Text, nullable=False),
    Column("category", String(50), nullable=True),
    Column(
        "created_at", DateTime(timezone=True), nullable=False
    ),
)
