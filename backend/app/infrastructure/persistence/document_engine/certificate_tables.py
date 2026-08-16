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

# ADR-045 T4 — Certificate domain tables (tenant-scoped). No attendance/
# payment/receipt/QR/payroll tables. Certificates reference T3 official
# documents + snapshots; artifacts live in T0 storage.
metadata = MetaData()

certificate_config_table = Table(
    "certificate_configs",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("template_id", String(36), nullable=False),
    Column("template_version", Integer, nullable=False),
    Column("locale", String(20), nullable=True),
    Column("numbering_enabled", Boolean, nullable=False),
    Column("numbering_prefix", String(20), nullable=False),
    Column("next_sequence", Integer, nullable=False),
    Column("eligible_level_ids", Text, nullable=False),
    Column("active_policy_id", String(36), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("version", Integer, nullable=False),
)

completion_policy_table = Table(
    "completion_policies",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("code", String(50), nullable=False),
    Column("name", String(100), nullable=False),
    Column("criteria", Text, nullable=False),
    Column("is_active", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("version", Integer, nullable=False),
    UniqueConstraint("tenant_id", "code", name="uq_completion_policy_code_per_tenant"),
)

certificates_table = Table(
    "certificates",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("achievement_context_type", String(30), nullable=False),
    Column("context_ref", String(200), nullable=False),
    Column("student_id", String(36), nullable=True),
    Column("policy_id", String(36), nullable=True),
    Column("policy_snapshot", Text, nullable=False),
    Column("eligibility_evaluation", Text, nullable=False),
    Column("certificate_number", String(50), nullable=True),
    Column("lifecycle", String(20), nullable=False),
    Column("official_document_id", String(36), nullable=True),
    Column("snapshot_id", String(36), nullable=True),
    Column("reissued_from_id", String(36), nullable=True),
    Column("reissued_to_id", String(36), nullable=True),
    Column("issued_at", DateTime(timezone=True), nullable=True),
    Column("issued_by", String(36), nullable=True),
    Column("revoked_at", DateTime(timezone=True), nullable=True),
    Column("revoked_by", String(36), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("version", Integer, nullable=False),
)

certificate_audit_events_table = Table(
    "certificate_audit_events",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("event", String(50), nullable=False),
    Column("certificate_id", String(36), nullable=False),
    Column("actor", String(36), nullable=True),
    Column("details", Text, nullable=True),
    Column("occurred_at", DateTime(timezone=True), nullable=False),
)
