from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table

metadata = MetaData()

enrollment_table = Table(
    "enrollments",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("student_id", String(36), nullable=False, default=""),
    Column("group_id", String(36), nullable=False, default=""),
    Column("level_code", String(20), nullable=False, default=""),
    Column("level_name", String(255), nullable=False, default=""),
    Column("status", String(20), nullable=False, default="PENDING"),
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
