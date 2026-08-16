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

# ADR-045 T1 — generic template domain. No business document meaning
# encoded (no report/certificate/receipt columns).
metadata = MetaData()

template_table = Table(
    "templates",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("code", String(50), nullable=False),
    Column("name", String(100), nullable=False),
    Column("is_active", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("created_by", String(36), nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("updated_by", String(36), nullable=True),
    Column("version", Integer, nullable=False),
    UniqueConstraint("tenant_id", "code", name="uq_template_code_per_tenant"),
)

template_version_table = Table(
    "template_versions",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("template_id", String(36), nullable=False),
    Column("number", Integer, nullable=False),
    Column("status", String(20), nullable=False),
    Column("effective_from", DateTime(timezone=True), nullable=True),
    Column("definition_id", String(36), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("created_by", String(36), nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("updated_by", String(36), nullable=True),
    Column("version", Integer, nullable=False),
    UniqueConstraint("template_id", "number", name="uq_template_version_number"),
)

template_definition_table = Table(
    "template_definitions",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("version_id", String(36), nullable=False),
    Column("body_html", Text, nullable=False),
    Column("allowed_schema", Text, nullable=False),
    Column("bindings", Text, nullable=False),
    Column("output_capabilities", Text, nullable=False),
    Column("asset_refs", Text, nullable=False),
    Column("localization_variants", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("version", Integer, nullable=False),
    UniqueConstraint("version_id", name="uq_template_definition_version"),
)
