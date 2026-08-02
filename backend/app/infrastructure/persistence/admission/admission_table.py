from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
)

metadata = MetaData()

admission_request_table = Table(
    "admission_requests",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("person_first_name", String(100), nullable=False, default=""),
    Column("person_last_name", String(100), nullable=False, default=""),
    Column("person_email", String(255), nullable=False, default=""),
    Column("person_phone", String(20), nullable=False, default=""),
    Column("guardian_full_name", String(200), nullable=True),
    Column("guardian_relationship", String(50), nullable=True),
    Column("guardian_phone", String(20), nullable=True),
    Column("guardian_email", String(255), nullable=True),
    Column("desired_program_code", String(20), nullable=False),
    Column("desired_program_name", String(255), nullable=False),
    Column("desired_level_code", String(20), nullable=True),
    Column("desired_level_name", String(255), nullable=True),
    Column("preferred_schedule_days", String(255), nullable=True),
    Column("preferred_schedule_time_slot", String(50), nullable=True),
    Column("status", String(20), nullable=False, default="NEW"),
    Column("source", String(50), nullable=False, default=""),
    Column("version", Integer, nullable=False, default=1),
    Column("created_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)),
    Column("updated_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)),
)

contact_attempt_table = Table(
    "admission_contact_attempts",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("admission_request_id", String(36), ForeignKey("admission_requests.id", ondelete="CASCADE"), nullable=False),
    Column("attempted_at", DateTime(timezone=True), nullable=True),
    Column("result", String(100), nullable=False, default=""),
    Column("notes", String(500), nullable=False, default=""),
    Column("created_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)),
)

admission_note_table = Table(
    "admission_notes",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("admission_request_id", String(36), ForeignKey("admission_requests.id", ondelete="CASCADE"), nullable=False),
    Column("content", String(2000), nullable=False, default=""),
    Column("created_by", String(100), nullable=False, default=""),
    Column("created_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)),
)
