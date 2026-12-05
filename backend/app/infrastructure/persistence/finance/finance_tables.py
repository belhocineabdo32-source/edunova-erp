from __future__ import annotations

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ENUM as PgEnum

# ADR-035 §4/§8 — ratified core-table shapes, 1:1 with the live legacy
# tables ``financial_contracts`` / ``invoices`` / ``payments`` (created by
# the initial schema; additive columns ``tenant_id`` + ``version`` from
# migration c9d4e5f6a7b8 ``bcmp008_finance_modernization``). FKs live in
# PG (enrollment/school anchors + the contract->invoice->payment chain) —
# core tables mirror shapes only (BCMP-002/003/004/005/006/007
# precedent). Statuses map to the live PG enums (``contractstatus`` /
# ``invoicestatus`` / ``paymentmethod``, ``create_type=False`` — the
# types already exist; sqlite compiles to VARCHAR). Tenant-by-construction:
# ``tenant_id`` NOT NULL, mirroring legacy ``school_id`` (ADR-027 — the
# mapper writes BOTH columns from the aggregate's tenant — single writer,
# no drift; BCMP-004 ``program_table`` precedent).
metadata = MetaData()

contract_status_type = PgEnum(
    "DRAFT", "ACTIVE", "COMPLETED", "CANCELLED",
    name="contractstatus",
    create_type=False,
)

invoice_status_type = PgEnum(
    "PENDING", "PARTIALLY_PAID", "PAID", "CANCELLED",
    name="invoicestatus",
    create_type=False,
)

payment_method_type = PgEnum(
    "CASH", "CHEQUE", "CARD", "BANK_TRANSFER", "ONLINE", "WALLET",
    name="paymentmethod",
    create_type=False,
)

invoice_line_type = PgEnum(
    "TUITION", "REGISTRATION", "BOOKS", "MATERIALS", "ACTIVITIES",
    name="invoicelinetype",
    create_type=False,
)

# ADR-049 §3.1 — OPEN / CLOSED only; CLOSED is terminal.
billing_account_status_type = PgEnum(
    "OPEN", "CLOSED",
    name="billingaccountstatus",
    create_type=False,
)

financial_contracts_table = Table(
    "financial_contracts",
    metadata,
    Column("id", String(36), primary_key=True),
    # Legacy tenant column (NOT NULL, FK -> schools.id) — kept; the mapper
    # writes it from the aggregate tenant (ADR-027 zero-translation
    # mirror; BCMP-004 precedent).
    Column("school_id", String(36), nullable=False),
    # Reference-only FK identity anchor (ADR-035 §6) — enrollment.
    Column("enrollment_id", String(36), nullable=False),
    Column("currency", String(10), nullable=False),
    Column("base_amount", Numeric(12, 2), nullable=False),
    Column("discount_amount", Numeric(12, 2), nullable=False),
    Column("registration_fee", Numeric(12, 2), nullable=False),
    Column("status", contract_status_type, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    # ADR-035 §8 — additive modernization columns.
    Column("tenant_id", String(36), nullable=False),
    Column("version", Integer, nullable=False),
    # ADR-048 (GC-1 = B) — the explicit monthly fee; NULL on legacy
    # contracts (never billed monthly, Q8).
    Column("monthly_amount", Numeric(12, 2), nullable=True),
    # P2 (GC-8, bounded) — audited discount; NULL on legacy rows.
    Column("discount_reason", String(300), nullable=True),
    Column("discount_actor_id", String(36), nullable=True),
    # S4 (F-DP-03) — the book-package fee captured at contracting time and
    # the package version it came from. NULL on contracts whose group has
    # no priced package (and on legacy rows).
    Column("book_fee", Numeric(12, 2), nullable=True),
    Column("book_package_version_id", String(36), nullable=True),
    CheckConstraint(
        "book_fee IS NULL OR (book_fee >= 0 AND "
        "book_package_version_id IS NOT NULL)",
        name="ck_contract_book_fee_provenance",
    ),
)

invoices_table = Table(
    "invoices",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("school_id", String(36), nullable=False),
    Column("contract_id", String(36), nullable=False),
    Column("number", String(50), nullable=False),
    Column("due_date", Date, nullable=False),
    Column("amount", Numeric(12, 2), nullable=False),
    Column("balance", Numeric(12, 2), nullable=False),
    Column("status", invoice_status_type, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("tenant_id", String(36), nullable=False),
    Column("version", Integer, nullable=False),
    # ADR-048 (GC-1 = B) — the billing period; both NULL on the legacy
    # one-shot invoice.
    Column("period_start", Date, nullable=True),
    Column("period_end", Date, nullable=True),
    # Live constraint parity (uq_invoice_number_per_contract — the PG
    # migration creates the named constraint; inline for the sqlite test
    # schema — BCMP-006 precedent).
    UniqueConstraint("contract_id", "number", name="uq_invoice_number_per_contract"),
    # ADR-048 — one invoice per (contract, period); a partial index so the
    # legacy rows (period_start IS NULL) are never affected.
    Index(
        "uq_invoice_period_per_contract",
        "contract_id",
        "period_start",
        unique=True,
        sqlite_where=text("period_start IS NOT NULL"),
        postgresql_where=text("period_start IS NOT NULL"),
    ),
)

invoice_lines_table = Table(
    "invoice_lines",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("invoice_id", String(36), nullable=False),
    Column("line_type", invoice_line_type, nullable=False),
    Column("description", String(200), nullable=True),
    Column("amount", Numeric(12, 2), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    # P2 invariant at the storage boundary: no negative components.
    CheckConstraint(
        "amount >= 0", name="ck_invoice_line_amount_non_negative"
    ),
)


payments_table = Table(
    "payments",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("school_id", String(36), nullable=False),
    # ADR-049 §3.3 — exactly one anchor (XOR). Invoice payments keep the
    # pre-ADR-049 shape; account payments leave invoice_id NULL.
    Column("invoice_id", String(36), nullable=True),
    Column("billing_account_id", String(36), nullable=True),
    Column("amount", Numeric(12, 2), nullable=False),
    Column("method", payment_method_type, nullable=False),
    Column("reference", String(100), nullable=True),
    Column("paid_at", DateTime(timezone=True), nullable=False),
    Column("tenant_id", String(36), nullable=False),
    Column("version", Integer, nullable=False),
    CheckConstraint(
        "(invoice_id IS NOT NULL AND billing_account_id IS NULL) OR "
        "(invoice_id IS NULL AND billing_account_id IS NOT NULL)",
        name="ck_payment_single_anchor",
    ),
)

billing_accounts_table = Table(
    "billing_accounts",
    metadata,
    # ADR-049 §3.1 — Finance-owned collection account. No balance column
    # (D-4: derived), no guardian_id, no family_id.
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("currency", String(10), nullable=False),
    Column("label", String(200), nullable=False),
    Column("status", billing_account_status_type, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("closed_at", DateTime(timezone=True), nullable=True),
    Column("version", Integer, nullable=False),
)

billing_account_members_table = Table(
    "billing_account_members",
    metadata,
    # ADR-049 §3.2 — membership keyed by student_id (D-6). Multiple
    # accounts per student are allowed (Q2): no UNIQUE(tenant, student).
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("billing_account_id", String(36), nullable=False),
    Column("student_id", String(36), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    UniqueConstraint(
        "tenant_id",
        "billing_account_id",
        "student_id",
        name="uq_billing_account_member",
    ),
)

payment_allocations_table = Table(
    "payment_allocations",
    metadata,
    # ADR-050 §3.1 — account credit applied to one invoice. No payment_id:
    # allocation consumes derived account credit, not a specific payment.
    # Append-only: correction is a reversal row (A-5).
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("billing_account_id", String(36), nullable=False),
    Column("invoice_id", String(36), nullable=False),
    Column("amount", Numeric(12, 2), nullable=False),
    Column("actor_id", String(36), nullable=False),
    Column("reason", String(300), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("reversal_of_id", String(36), nullable=True),
    Column("version", Integer, nullable=False),
    CheckConstraint("amount > 0", name="ck_allocation_amount_positive"),
    # One reversal per allocation; NULLs are distinct in PostgreSQL and
    # SQLite so normal allocations are unaffected.
    UniqueConstraint(
        "reversal_of_id", name="uq_payment_allocation_reversal"
    ),
)

refunds_table = Table(
    "refunds",
    metadata,
    Column("id", String(36), primary_key=True),
    # ADR-040 §7/§15 — tenant_id NOT NULL by construction (ADR-027); NO
    # legacy ``school_id`` mirror: refunds have no legacy table to mirror
    # (the mirror exists only on the 3 certified legacy tables).
    Column("tenant_id", String(36), nullable=False),
    # Reference-only FK anchors (single-writer: Finance owns refunds; the
    # referenced facts stay owned by their aggregates — ADR-040 §4).
    Column("contract_id", String(36), nullable=False),
    Column("invoice_id", String(36), nullable=False),
    Column("payment_id", String(36), nullable=True),
    Column("amount", Numeric(12, 2), nullable=False),
    Column("reason", String(500), nullable=False),
    # S7 — the recorded cause token (CHECK-constrained) alongside the free
    # text; NULL only on rows recorded before the code was introduced.
    Column("reason_code", String(32), nullable=True),
    # S7 — the API identity that recorded the refund; NULL on legacy rows.
    Column("created_by", String(36), nullable=True),
    # Single ratified token (RT-2 single-step) — no enum, no status
    # machine (ADR-040 §15: status token deferred to implementation
    # review -> plain token column, server-default RECORDED).
    Column("status", String(20), nullable=False),
    # RT-4 — data-only recordings; EduNova never executes money movement.
    Column("return_method", String(20), nullable=True),
    Column("external_reference", String(100), nullable=True),
    Column("idempotency_key", String(64), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("version", Integer, nullable=False),
    # ADR-040 §15 implementation-review resolution: idempotency for a
    # money fact needs DB-level uniqueness (A-7 — concurrent duplicate
    # submission cannot double-refund); named per the certified
    # ``uq_<scope>_<field>`` convention. Mirrored inline for the sqlite
    # test schema (invoices precedent).
    UniqueConstraint(
        "tenant_id", "idempotency_key", name="uq_refund_idempotency_per_tenant"
    ),
    CheckConstraint(
        "reason_code IS NULL OR reason_code IN "
        "('DUPLICATE','WITHDRAWAL','OVERPAYMENT','ERROR','GOODWILL','OTHER')",
        name="ck_refund_reason_code",
    ),
)


book_sales_table = Table(
    "book_sales",
    metadata,
    # S5 (F-DP-04) — books sold to a student on their existing enrollment
    # contract. One financial obligation per sale; the unit price is
    # captured here at sale time (never re-read from the catalogue).
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("student_id", String(36), nullable=False),
    Column("enrollment_id", String(36), nullable=False),
    Column("contract_id", String(36), nullable=False),
    Column("invoice_id", String(36), nullable=False),
    Column("currency", String(10), nullable=False),
    Column("total_amount", Numeric(12, 2), nullable=False),
    Column("sold_at", DateTime(timezone=True), nullable=False),
    Column("sold_by", String(36), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("version", Integer, nullable=False),
    CheckConstraint("total_amount >= 0", name="ck_book_sale_total_non_negative"),
)

book_sale_items_table = Table(
    "book_sale_items",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("book_sale_id", String(36), nullable=False),
    # Product identity (entity) + the version whose price was captured.
    Column("product_entity_id", String(36), nullable=False),
    Column("product_version_id", String(36), nullable=True),
    Column("product_name", String(200), nullable=False),
    Column("quantity", Integer, nullable=False),
    Column("unit_amount", Numeric(12, 2), nullable=False),
    Column("line_amount", Numeric(12, 2), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    CheckConstraint("quantity >= 1", name="ck_book_sale_item_quantity"),
    CheckConstraint(
        "unit_amount >= 0 AND line_amount >= 0",
        name="ck_book_sale_item_amounts",
    ),
    Index("ix_book_sale_items_sale", "tenant_id", "book_sale_id"),
)