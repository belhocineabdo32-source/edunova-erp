from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
)

metadata = MetaData()

attendance_sessions_table = Table(
    "attendance_sessions",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("lesson_id", String(36), nullable=False),
    Column("group_id", String(36), nullable=False),
    Column("date", DateTime(timezone=True), nullable=False),
    Column("status", String(20), nullable=False, default="RECORDING"),
    Column("published_at", DateTime(timezone=True), nullable=True),
    Column("corrected_at", DateTime(timezone=True), nullable=True),
    Column("correction_reason", Text, nullable=True),
    Column("corrected_by", String(100), nullable=True),
    Column("locked", Boolean, nullable=False, default=False),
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

attendance_entries_table = Table(
    "attendance_entries",
    metadata,
    Column("id", String(36), primary_key=True),
    Column(
        "session_id",
        String(36),
        ForeignKey("attendance_sessions.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("student_id", String(36), nullable=False),
    Column("status", String(20), nullable=False, default="PRESENT"),
    Column("minutes_late", Integer, nullable=True),
    Column("reason", Text, nullable=True),
    Column("recorded_by", String(100), nullable=False, default=""),
    Column("recorded_at", DateTime(timezone=True), nullable=True),
    Column("lesson_consumption", String(20), nullable=True),
    Column("make_up_lesson_id", String(36), nullable=True),
    Column("note", Text, nullable=True),
)

attendance_entry_history_table = Table(
    "attendance_entry_history",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column(
        "entry_id",
        String(36),
        ForeignKey("attendance_entries.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("status", String(20), nullable=False),
    Column("minutes_late", Integer, nullable=True),
    Column("reason", Text, nullable=True),
    Column("recorded_by", String(100), nullable=True),
    Column("recorded_at", DateTime(timezone=True), nullable=True),
    Column("lesson_consumption", String(20), nullable=True),
    Column("make_up_lesson_id", String(36), nullable=True),
    Column("note", Text, nullable=True),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
)
