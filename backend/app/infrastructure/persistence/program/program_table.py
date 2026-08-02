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
    UniqueConstraint,
)

metadata = MetaData()

program_table = Table(
    "program_aggregates",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("code", String(20), nullable=False),
    Column("name", String(255), nullable=False),
    Column("status", String(20), nullable=False, default="DRAFT"),
    Column("version", Integer, nullable=False, default=1),
    Column("created_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)),
    Column("updated_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)),
    UniqueConstraint("code", name="uq_program_ddd_code"),
)

level_table = Table(
    "program_levels",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("program_id", String(36), ForeignKey("program_aggregates.id", ondelete="CASCADE"), nullable=False),
    Column("sequence_number", Integer, nullable=False),
    Column("code", String(10), nullable=True),
    Column("name", String(255), nullable=False, default=""),
    Column("book_package_id", String(36), ForeignKey("book_packages.id", ondelete="SET NULL"), nullable=True),
    Column("assessment_plan_id", String(36), ForeignKey("assessment_plans.id", ondelete="SET NULL"), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)),
    Column("updated_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)),
    UniqueConstraint("program_id", "sequence_number", name="uq_program_level_sequence"),
)

book_package_table = Table(
    "book_packages",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("name", String(255), nullable=False),
    Column("description", String(255), nullable=False, default=""),
    Column("price_amount", Numeric(12, 2), nullable=True),
    Column("price_currency", String(3), nullable=False, default="DZD"),
    Column("created_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)),
    Column("updated_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)),
)

assessment_plan_table = Table(
    "assessment_plans",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("name", String(255), nullable=False),
    Column("description", String(255), nullable=False, default=""),
    Column("created_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)),
    Column("updated_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)),
)
