"""ADR-044 Phase 2 — Books configuration tables (ratified TD §B).

Four additive, tenant-scoped tables following the Phase-1 column
conventions (school_id + tenant_id parity, String(36) ids, timezone-aware
datetimes, optimistic version). No BookSale tables (non-goal). No ISBN
column (Q-B2 excluded). No quantity column on items (Q-B4 OPEN).

Index note: the partial operational-code uniqueness key is exactly the
ratified TD §B form — ``(tenant_id, code) WHERE status='ACTIVE'`` — so an
operational code is unique per tenant among ACTIVE versions (§K.7). A
successor version must therefore carry a different code or be prepared
after retiring the current version (retirement leaves resolution but never
deletes rows — TD §C.5/§D).
"""
from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    UniqueConstraint,
    text,
)

metadata = MetaData()

book_source_books_table = Table(
    "book_source_books",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("school_id", String(36), nullable=False),
    Column("tenant_id", String(36), nullable=False),
    Column("title", String(200), nullable=False),
    Column("publisher_ref", String(200), nullable=True),
    Column("resource_type", String(30), nullable=True),
    Column("cefr", String(10), nullable=True),
    Column("is_active", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("created_by", String(36), nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("updated_by", String(36), nullable=True),
    Column("version", Integer, nullable=False),
    UniqueConstraint(
        "tenant_id", "title", "publisher_ref",
        name="uq_book_source_book_identity_per_tenant",
    ),
    Index("ix_book_source_books_tenant_active", "tenant_id", "is_active"),
)

book_products_table = Table(
    "book_products",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("entity_id", String(36), nullable=False),
    Column("school_id", String(36), nullable=False),
    Column("tenant_id", String(36), nullable=False),
    Column("level_id", String(36), nullable=False),
    Column("source_book_id", String(36), ForeignKey("book_source_books.id"), nullable=False),
    Column("name", String(100), nullable=False),
    Column("code", String(20), nullable=False),
    Column("display_order", Integer, nullable=False),
    Column("scope_id", String(36), nullable=True),
    Column("effective_from", Date, nullable=False),
    Column("status", String(20), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("created_by", String(36), nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("updated_by", String(36), nullable=True),
    Column("version", Integer, nullable=False),
    UniqueConstraint(
        "tenant_id", "entity_id", "effective_from",
        name="uq_book_product_version_per_date",
    ),
    Index(
        "uq_book_product_code_active",
        "tenant_id", "code",
        unique=True,
        postgresql_where=text("status = 'ACTIVE'"),
        sqlite_where=text("status = 'ACTIVE'"),
    ),
    Index("ix_book_products_tenant_level_status", "tenant_id", "level_id", "status"),
    Index("ix_book_products_entity", "tenant_id", "entity_id", "effective_from"),
    Index("ix_book_products_source", "tenant_id", "source_book_id"),
)

book_packages_table = Table(
    "book_packages",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("entity_id", String(36), nullable=False),
    Column("school_id", String(36), nullable=False),
    Column("tenant_id", String(36), nullable=False),
    Column("level_id", String(36), nullable=False),
    Column("name", String(100), nullable=False),
    Column("code", String(20), nullable=False),
    Column("description", String(255), nullable=True),
    Column("display_order", Integer, nullable=False),
    # S4 (F-DP-03) — price carried by the package VERSION. NULL means "no
    # price recorded" (legacy/configuration-only rows); a priced row always
    # carries its currency. Numeric(12,2) matches the Finance money types.
    Column("price_amount", Numeric(12, 2), nullable=True),
    Column("currency", String(10), nullable=True),
    Column("effective_from", Date, nullable=False),
    Column("status", String(20), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("created_by", String(36), nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("updated_by", String(36), nullable=True),
    Column("version", Integer, nullable=False),
    UniqueConstraint(
        "tenant_id", "entity_id", "effective_from",
        name="uq_book_package_version_per_date",
    ),
    Index(
        "uq_book_package_code_active",
        "tenant_id", "code",
        unique=True,
        postgresql_where=text("status = 'ACTIVE'"),
        sqlite_where=text("status = 'ACTIVE'"),
    ),
    Index("ix_book_packages_tenant_level_status", "tenant_id", "level_id", "status"),
    Index("ix_book_packages_entity", "tenant_id", "entity_id", "effective_from"),
)

book_package_items_table = Table(
    "book_package_items",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("school_id", String(36), nullable=False),
    Column("tenant_id", String(36), nullable=False),
    Column("package_version_id", String(36), ForeignKey("book_packages.id"), nullable=False),
    Column("product_entity_id", String(36), nullable=False),
    Column("product_version_id", String(36), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("created_by", String(36), nullable=True),
    UniqueConstraint(
        "tenant_id", "package_version_id", "product_entity_id",
        name="uq_book_package_item_membership",
    ),
    Index("ix_book_package_items_product", "tenant_id", "product_entity_id"),
)
