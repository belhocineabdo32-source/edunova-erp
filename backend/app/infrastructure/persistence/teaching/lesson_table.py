from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table

metadata = MetaData()

lesson_table = Table(
    "lessons",
    metadata,
    Column("id", String(36), primary_key=True),
    # ADR-028 §9 / BCMP-001: tenant column mirrors ADR-027 (tenant = school, 1:1).
    # Every DDD query is scoped by tenant_id (ID-008A F4 pattern).
    Column("tenant_id", String(36), nullable=False, index=True),
    Column("group_id", String(36), nullable=False, index=True),
    Column("lesson_number", Integer, nullable=False),
    Column("unit_number", Integer, nullable=True),
    Column("level_code", String(20), nullable=False, default=""),
    Column("program_code", String(20), nullable=False, default=""),
    Column("teacher_id", String(36), nullable=False, default="", index=True),
    Column("teacher_name", String(255), nullable=False, default=""),
    Column("date", DateTime(timezone=True), nullable=True),
    Column("start_time", DateTime(timezone=True), nullable=True),
    Column("end_time", DateTime(timezone=True), nullable=True),
    Column("topic", String(255), nullable=True),
    Column("materials_covered", String(500), nullable=True),
    Column("teacher_notes", String(1000), nullable=True),
    Column("substitute_teacher_id", String(36), nullable=True),
    Column("substitute_teacher_name", String(255), nullable=True),
    Column("postponement_reason", String(500), nullable=True),
    Column("cancellation_reason", String(500), nullable=True),
    Column("status", String(20), nullable=False, default="SCHEDULED"),
    Column("unit_last_lesson_number", Integer, nullable=True),
    Column("level_last_lesson_number", Integer, nullable=True),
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
