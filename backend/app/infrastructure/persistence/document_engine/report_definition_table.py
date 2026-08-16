from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
)

# ADR-045 T2 — Report / Operational Form configurations. One table with a
# category discriminant (REPORT vs OPERATIONAL_FORM stay distinct
# business concepts — Q1). No official-document lifecycle fields (T3).
metadata = MetaData()

report_definition_table = Table(
    "report_definitions",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("category", String(20), nullable=False),
    Column("tenant_id", String(36), nullable=False),
    Column("code", String(50), nullable=False),
    Column("name", String(100), nullable=False),
    Column("data_source_code", String(100), nullable=False),
    Column("template_id", String(36), nullable=False),
    Column("template_version", Integer, nullable=False),
    Column("default_parameters", Text, nullable=False),
    Column("excel_schema", Text, nullable=True),
    Column("is_active", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("created_by", String(36), nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("updated_by", String(36), nullable=True),
    Column("version", Integer, nullable=False),
    UniqueConstraint(
        "tenant_id", "category", "code",
        name="uq_report_definition_code_per_category_tenant",
    ),
)
