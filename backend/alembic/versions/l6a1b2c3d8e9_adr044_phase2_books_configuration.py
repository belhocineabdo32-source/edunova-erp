"""ADR-044 Phase 2 — Books Configuration tables.

Creates the four additive, tenant-scoped configuration tables (ratified
TD §B): ``book_source_books``, ``book_products``, ``book_packages``,
``book_package_items``.

* Additive and data-preserving — no existing table is touched, altered or
  dropped (SQLite/PG alike).
* Tenant-safe — every table carries ``tenant_id`` (+ legacy ``school_id``
  parity mirror, ADR-027).
* Version-aware — ``version`` optimistic-concurrency columns on the
  versioned rows.
* Hard FKs (TD §B): ``book_products.source_book_id -> book_source_books.id``
  and ``book_package_items.package_version_id -> book_packages.id``.
  ``level_id`` / ``scope_id`` reference Phase-1 tables with tenant equality
  enforced at the application layer (existing convention — no composite
  cross-table FKs).
* Partial operational-code uniqueness exactly per TD §B:
  ``(tenant_id, code) WHERE status = 'ACTIVE'`` (dual-dialect — PostgreSQL
  and SQLite where-clauses).
* NO BookSale tables (non-goal); NO ISBN column (Q-B2 excluded); NO
  quantity column on items (Q-B4 remains OPEN).
* Downgrade-safe: drops the four tables in reverse dependency order
  (items -> packages -> products -> source books).
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "l6a1b2c3d8e9"
down_revision = "k5f0a2c3e7b9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "book_source_books",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("school_id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("publisher_ref", sa.String(length=200), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_by", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.UniqueConstraint(
            "tenant_id", "title", "publisher_ref",
            name="uq_book_source_book_identity_per_tenant",
        ),
    )
    op.create_index(
        "ix_book_source_books_tenant_active",
        "book_source_books", ["tenant_id", "is_active"], unique=False,
    )

    op.create_table(
        "book_products",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("entity_id", sa.String(length=36), nullable=False),
        sa.Column("school_id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("level_id", sa.String(length=36), nullable=False),
        sa.Column("source_book_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("scope_id", sa.String(length=36), nullable=True),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_by", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_book_id"], ["book_source_books.id"],
        ),
        sa.UniqueConstraint(
            "tenant_id", "entity_id", "effective_from",
            name="uq_book_product_version_per_date",
        ),
    )
    op.create_index(
        "uq_book_product_code_active", "book_products", ["tenant_id", "code"],
        unique=True,
        postgresql_where=sa.text("status = 'ACTIVE'"),
        sqlite_where=sa.text("status = 'ACTIVE'"),
    )
    op.create_index(
        "ix_book_products_tenant_level_status",
        "book_products", ["tenant_id", "level_id", "status"], unique=False,
    )
    op.create_index(
        "ix_book_products_entity",
        "book_products", ["tenant_id", "entity_id", "effective_from"], unique=False,
    )
    op.create_index(
        "ix_book_products_source",
        "book_products", ["tenant_id", "source_book_id"], unique=False,
    )

    op.create_table(
        "book_packages",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("entity_id", sa.String(length=36), nullable=False),
        sa.Column("school_id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("level_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_by", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.UniqueConstraint(
            "tenant_id", "entity_id", "effective_from",
            name="uq_book_package_version_per_date",
        ),
    )
    op.create_index(
        "uq_book_package_code_active", "book_packages", ["tenant_id", "code"],
        unique=True,
        postgresql_where=sa.text("status = 'ACTIVE'"),
        sqlite_where=sa.text("status = 'ACTIVE'"),
    )
    op.create_index(
        "ix_book_packages_tenant_level_status",
        "book_packages", ["tenant_id", "level_id", "status"], unique=False,
    )
    op.create_index(
        "ix_book_packages_entity",
        "book_packages", ["tenant_id", "entity_id", "effective_from"], unique=False,
    )

    op.create_table(
        "book_package_items",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("school_id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("package_version_id", sa.String(length=36), nullable=False),
        sa.Column("product_entity_id", sa.String(length=36), nullable=False),
        sa.Column("product_version_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.ForeignKeyConstraint(
            ["package_version_id"], ["book_packages.id"],
        ),
        sa.UniqueConstraint(
            "tenant_id", "package_version_id", "product_entity_id",
            name="uq_book_package_item_membership",
        ),
    )
    op.create_index(
        "ix_book_package_items_product",
        "book_package_items", ["tenant_id", "product_entity_id"], unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_book_package_items_product", table_name="book_package_items",
    )
    op.drop_table("book_package_items")

    op.drop_index(
        "ix_book_packages_entity", table_name="book_packages",
    )
    op.drop_index(
        "ix_book_packages_tenant_level_status", table_name="book_packages",
    )
    op.drop_index("uq_book_package_code_active", table_name="book_packages")
    op.drop_table("book_packages")

    op.drop_index("ix_book_products_source", table_name="book_products")
    op.drop_index(
        "ix_book_products_entity", table_name="book_products",
    )
    op.drop_index(
        "ix_book_products_tenant_level_status", table_name="book_products",
    )
    op.drop_index("uq_book_product_code_active", table_name="book_products")
    op.drop_table("book_products")

    op.drop_index(
        "ix_book_source_books_tenant_active", table_name="book_source_books",
    )
    op.drop_table("book_source_books")
