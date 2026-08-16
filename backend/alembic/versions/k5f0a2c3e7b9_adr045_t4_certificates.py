"""ADR-045 T4 — certificate tables (certificates, certificate_configs,
completion_policies, certificate_audit_events).

Additive, tenant-safe, downgrade-capable, data-preserving (on downgrade
only the certificate tables are dropped — no other table is touched).
No attendance/payment/receipt/QR/payroll tables.
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "k5f0a2c3e7b9"
down_revision = "j4e9f1b2d6a8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "certificate_configs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("template_id", sa.String(36), nullable=False),
        sa.Column("template_version", sa.Integer(), nullable=False),
        sa.Column("locale", sa.String(20), nullable=True),
        sa.Column("numbering_enabled", sa.Boolean(), nullable=False),
        sa.Column("numbering_prefix", sa.String(20), nullable=False),
        sa.Column("next_sequence", sa.Integer(), nullable=False),
        sa.Column("eligible_level_ids", sa.Text(), nullable=False),
        sa.Column("active_policy_id", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
    )
    op.create_table(
        "completion_policies",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("code", sa.String(50), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("criteria", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.UniqueConstraint("tenant_id", "code", name="uq_completion_policy_code_per_tenant"),
    )
    op.create_table(
        "certificates",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("achievement_context_type", sa.String(30), nullable=False),
        sa.Column("context_ref", sa.String(200), nullable=False),
        sa.Column("student_id", sa.String(36), nullable=True),
        sa.Column("policy_id", sa.String(36), nullable=True),
        sa.Column("policy_snapshot", sa.Text(), nullable=False),
        sa.Column("eligibility_evaluation", sa.Text(), nullable=False),
        sa.Column("certificate_number", sa.String(50), nullable=True),
        sa.Column("lifecycle", sa.String(20), nullable=False),
        sa.Column("official_document_id", sa.String(36), nullable=True),
        sa.Column("snapshot_id", sa.String(36), nullable=True),
        sa.Column("reissued_from_id", sa.String(36), nullable=True),
        sa.Column("reissued_to_id", sa.String(36), nullable=True),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("issued_by", sa.String(36), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_by", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
    )
    op.create_table(
        "certificate_audit_events",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("event", sa.String(50), nullable=False),
        sa.Column("certificate_id", sa.String(36), nullable=False),
        sa.Column("actor", sa.String(36), nullable=True),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("certificate_audit_events")
    op.drop_table("certificates")
    op.drop_table("completion_policies")
    op.drop_table("certificate_configs")
