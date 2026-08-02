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
)

metadata = MetaData()

group_table = Table(
    "groups",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("name", String(255), nullable=False, default=""),
    Column("status", String(20), nullable=False, default="PLANNED"),
    Column("program_code", String(20), nullable=False, default=""),
    Column("program_name", String(255), nullable=False, default=""),
    Column("level_code", String(20), nullable=False, default=""),
    Column("level_name", String(255), nullable=False, default=""),
    Column("capacity", Integer, nullable=False, default=0),
    Column("tuition_amount", Numeric(12, 2), nullable=False, default=0),
    Column("tuition_currency", String(3), nullable=False, default="DZD"),
    Column("version", Integer, nullable=False, default=1),
    Column("created_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)),
    Column("updated_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)),
)

group_teacher_assignment_table = Table(
    "group_teacher_assignments",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("group_id", String(36), ForeignKey("groups.id", ondelete="CASCADE"), nullable=False),
    Column("teacher_id", String(36), nullable=False, default=""),
    Column("teacher_name", String(255), nullable=False, default=""),
    Column("from_lesson", Integer, nullable=False, default=1),
    Column("assigned_at", DateTime(timezone=True), nullable=True),
    Column("assigned_by", String(100), nullable=False, default=""),
)

group_schedule_assignment_table = Table(
    "group_schedule_assignments",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("group_id", String(36), ForeignKey("groups.id", ondelete="CASCADE"), nullable=False),
    Column("days", String(255), nullable=False, default=""),
    Column("time_slot", String(50), nullable=False, default=""),
    Column("room", String(50), nullable=False, default=""),
    Column("assigned_at", DateTime(timezone=True), nullable=True),
    Column("assigned_by", String(100), nullable=False, default=""),
)

group_tuition_history_table = Table(
    "group_tuition_history",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("group_id", String(36), ForeignKey("groups.id", ondelete="CASCADE"), nullable=False),
    Column("amount", Numeric(12, 2), nullable=False, default=0),
    Column("currency", String(3), nullable=False, default="DZD"),
    Column("effective_from", DateTime(timezone=True), nullable=True),
    Column("changed_at", DateTime(timezone=True), nullable=True),
    Column("changed_by", String(100), nullable=False, default=""),
)

group_capacity_history_table = Table(
    "group_capacity_history",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("group_id", String(36), ForeignKey("groups.id", ondelete="CASCADE"), nullable=False),
    Column("capacity", Integer, nullable=False, default=0),
    Column("reason", String(500), nullable=False, default=""),
    Column("changed_at", DateTime(timezone=True), nullable=True),
    Column("changed_by", String(100), nullable=False, default=""),
)
