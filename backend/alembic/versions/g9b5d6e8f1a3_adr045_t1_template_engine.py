"""ADR-045 T1 — Template + Rendering Engine foundation tables.

Additive-only migration creating:

  * ``templates``               — tenant-owned generic template container
                                  (code unique per tenant; active flag)
  * ``template_versions``       — DRAFT/PUBLISHED/RETIRED lifecycle;
                                  number unique per template; published
                                  versions immutable at application level
  * ``template_definitions``    — schema-driven definition content (body,
                                  allowed schema, bindings, capabilities,
                                  asset refs, localization variants);
                                  one definition per version

No business document tables (no certificates/receipts/reports). All
tenant-scoped with indexes. Downgrade drops exactly these three tables.
"""

import sqlalchemy as sa
from alembic import op

revision = "g9b5d6e8f1a3"
down_revision = "f8a3c4d2e9b1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "templates",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("updated_by", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "code", name="uq_template_code_per_tenant"),
    )
    op.create_index(
        op.f("ix_templates_tenant_id"), "templates", ["tenant_id"], unique=False
    )

    op.create_table(
        "template_versions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("template_id", sa.String(length=36), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("effective_from", sa.DateTime(), nullable=True),
        sa.Column("definition_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("updated_by", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("template_id", "number", name="uq_template_version_number"),
    )
    op.create_index(
        op.f("ix_template_versions_tenant_id"),
        "template_versions", ["tenant_id"], unique=False,
    )
    op.create_index(
        op.f("ix_template_versions_template_id"),
        "template_versions", ["template_id"], unique=False,
    )

    op.create_table(
        "template_definitions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("version_id", sa.String(length=36), nullable=False),
        sa.Column("body_html", sa.Text(), nullable=False),
        sa.Column("allowed_schema", sa.Text(), nullable=False),
        sa.Column("bindings", sa.Text(), nullable=False),
        sa.Column("output_capabilities", sa.Text(), nullable=False),
        sa.Column("asset_refs", sa.Text(), nullable=False),
        sa.Column("localization_variants", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("version_id", name="uq_template_definition_version"),
    )
    op.create_index(
        op.f("ix_template_definitions_tenant_id"),
        "template_definitions", ["tenant_id"], unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_template_definitions_tenant_id"),
        table_name="template_definitions",
    )
    op.drop_table("template_definitions")
    op.drop_index(
        op.f("ix_template_versions_template_id"), table_name="template_versions"
    )
    op.drop_index(
        op.f("ix_template_versions_tenant_id"), table_name="template_versions"
    )
    op.drop_table("template_versions")
    op.drop_index(op.f("ix_templates_tenant_id"), table_name="templates")
    op.drop_table("templates")
