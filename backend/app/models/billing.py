import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy import (
    Enum as SqlEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class ContractStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class InvoiceStatus(str, Enum):
    PENDING = "pending"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    CANCELLED = "cancelled"


class PaymentMethod(str, Enum):
    CASH = "cash"
    BANK_TRANSFER = "bank_transfer"
    CARD = "card"
    ONLINE = "online"
    WALLET = "wallet"
    CHEQUE = "cheque"


class InvoiceLineType(str, Enum):
    """P2 — invoice line-item categories (BR-FIN-007), production tokens."""

    TUITION = "TUITION"
    REGISTRATION = "REGISTRATION"
    BOOKS = "BOOKS"
    MATERIALS = "MATERIALS"
    ACTIVITIES = "ACTIVITIES"


class BillingAccountStatus(str, Enum):
    """ADR-049 §3.1 — OPEN / CLOSED only; CLOSED is terminal."""

    OPEN = "OPEN"
    CLOSED = "CLOSED"


class FinancialContract(Base):
    __tablename__ = "financial_contracts"
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    school_id: Mapped[str] = mapped_column(
        ForeignKey("schools.id"), nullable=False, index=True
    )
    enrollment_id: Mapped[str] = mapped_column(
        ForeignKey("enrollments.id"), nullable=False, unique=True, index=True
    )
    currency: Mapped[str] = mapped_column(String(10), default="DZD", nullable=False)
    base_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal(0), nullable=False
    )
    registration_fee: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal(0), nullable=False
    )
    status: Mapped[ContractStatus] = mapped_column(
        SqlEnum(ContractStatus), default=ContractStatus.DRAFT, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), nullable=False
    )
    # BCMP-008 additive columns (ADR-035 §8): tenant_id mirrors school_id
    # (ADR-027 zero translation), version = ConcurrencyToken.
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False, default="")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    # ADR-048 (GC-1 = B) — the explicit monthly fee; NULL on legacy rows.
    monthly_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    # P2 (GC-8, bounded) — audited discount; NULL on legacy rows.
    discount_reason: Mapped[str | None] = mapped_column(
        String(300), nullable=True
    )
    discount_actor_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True
    )
    # S4 (F-DP-03) — the captured book-package fee and version provenance.
    book_fee: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    book_package_version_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True
    )
    enrollment = relationship("Enrollment", back_populates="financial_contract")
    invoices = relationship(
        "Invoice", back_populates="contract", cascade="all, delete-orphan"
    )


class Invoice(Base):
    __tablename__ = "invoices"
    __table_args__ = (
        UniqueConstraint(
            "contract_id", "number", name="uq_invoice_number_per_contract"
        ),
        # ADR-048 — one invoice per (contract, period); partial so legacy
        # rows (period_start IS NULL) are untouched.
        Index(
            "uq_invoice_period_per_contract",
            "contract_id",
            "period_start",
            unique=True,
            sqlite_where=text("period_start IS NOT NULL"),
            postgresql_where=text("period_start IS NOT NULL"),
        ),
    )
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    school_id: Mapped[str] = mapped_column(
        ForeignKey("schools.id"), nullable=False, index=True
    )
    contract_id: Mapped[str] = mapped_column(
        ForeignKey("financial_contracts.id"), nullable=False, index=True
    )
    number: Mapped[str] = mapped_column(String(50), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    balance: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[InvoiceStatus] = mapped_column(
        SqlEnum(InvoiceStatus), default=InvoiceStatus.PENDING, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), nullable=False
    )
    # ADR-048 (GC-1 = B) — the billing period; NULL on the legacy one-shot
    # invoice.
    period_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    period_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    # BCMP-008 additive columns (ADR-035 §8): tenant_id mirrors school_id
    # (ADR-027 zero translation), version = ConcurrencyToken.
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False, default="")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    contract = relationship("FinancialContract", back_populates="invoices")
    payments = relationship(
        "Payment", back_populates="invoice", cascade="all, delete-orphan"
    )
    lines = relationship(
        "InvoiceLine", back_populates="invoice", cascade="all, delete-orphan"
    )


class InvoiceLine(Base):
    """P2 — one money component of an invoice (BR-FIN-007).

    ``SUM(amount)`` per invoice equals ``invoices.amount``; the
    application enforces it at creation and the migration backfills one
    ``TUITION`` line for every pre-P2 invoice.
    """

    __tablename__ = "invoice_lines"
    __table_args__ = (
        CheckConstraint(
            "amount >= 0", name="ck_invoice_line_amount_non_negative"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), nullable=False, index=True
    )
    invoice_id: Mapped[str] = mapped_column(
        ForeignKey("invoices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    line_type: Mapped[InvoiceLineType] = mapped_column(
        SqlEnum(InvoiceLineType, name="invoicelinetype"), nullable=False
    )
    description: Mapped[str | None] = mapped_column(String(200), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    invoice = relationship("Invoice", back_populates="lines")


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        # ADR-049 §3.3 (I-1) — exactly one anchor: an invoice payment OR
        # an account payment, never both and never neither.
        CheckConstraint(
            "(invoice_id IS NOT NULL AND billing_account_id IS NULL) OR "
            "(invoice_id IS NULL AND billing_account_id IS NOT NULL)",
            name="ck_payment_single_anchor",
        ),
    )
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    school_id: Mapped[str] = mapped_column(
        ForeignKey("schools.id"), nullable=False, index=True
    )
    # ADR-049 §3.3 — NULL on account payments; the invoice anchor stays
    # mandatory for invoice payments (factory-enforced).
    invoice_id: Mapped[str | None] = mapped_column(
        ForeignKey("invoices.id"), nullable=True, index=True
    )
    billing_account_id: Mapped[str | None] = mapped_column(
        ForeignKey("billing_accounts.id"), nullable=True, index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    method: Mapped[PaymentMethod] = mapped_column(
        SqlEnum(PaymentMethod), nullable=False
    )
    reference: Mapped[str | None] = mapped_column(String(100), nullable=True)
    paid_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), nullable=False
    )
    # BCMP-008 additive columns (ADR-035 §8): tenant_id mirrors school_id
    # (ADR-027 zero translation), version = ConcurrencyToken.
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False, default="")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    invoice = relationship("Invoice", back_populates="payments")


class Refund(Base):
    """BCMP-014 (ADR-040 §15) — refunds ORM anchor for the shared
    sqlite/test schema (create_all parity with the alembic PG migration
    b14c2d3e4f5a). Additive: the 3 certified legacy models above are
    untouched. No school_id column — refunds is a new table without a
    legacy counterpart (ADR-040 §7)."""

    __tablename__ = "refunds"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "idempotency_key",
            name="uq_refund_idempotency_per_tenant",
        ),
        CheckConstraint(
            "reason_code IS NULL OR reason_code IN "
            "('DUPLICATE','WITHDRAWAL','OVERPAYMENT','ERROR','GOODWILL',"
            "'OTHER')",
            name="ck_refund_reason_code",
        ),
    )
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), nullable=False, index=True
    )
    contract_id: Mapped[str] = mapped_column(
        ForeignKey("financial_contracts.id"), nullable=False
    )
    invoice_id: Mapped[str] = mapped_column(
        ForeignKey("invoices.id"), nullable=False
    )
    payment_id: Mapped[str | None] = mapped_column(
        ForeignKey("payments.id"), nullable=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    # S7 — the recorded cause token and the API identity that recorded it.
    reason_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), default="RECORDED", nullable=False
    )
    return_method: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )
    external_reference: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(64), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class BillingAccount(Base):
    """ADR-049 §3.1 — Finance-owned collection account.

    No balance column: the credit is derived from payments and
    allocations (ADR-049 D-4). No guardian/family column (ADR-037
    §18.7). ORM mirror only — the write-side shape is the Core table in
    ``finance_tables.py``.
    """

    __tablename__ = "billing_accounts"
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), nullable=False, index=True
    )
    currency: Mapped[str] = mapped_column(String(10), nullable=False)
    label: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[BillingAccountStatus] = mapped_column(
        SqlEnum(BillingAccountStatus, name="billingaccountstatus"),
        default=BillingAccountStatus.OPEN,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class BillingAccountMember(Base):
    """ADR-049 §3.2 — membership keyed by ``student_id`` (D-6).

    Multiple accounts per student are allowed (Q2), so there is no
    ``UNIQUE (tenant_id, student_id)``.
    """

    __tablename__ = "billing_account_members"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "billing_account_id",
            "student_id",
            name="uq_billing_account_member",
        ),
    )
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), nullable=False, index=True
    )
    billing_account_id: Mapped[str] = mapped_column(
        ForeignKey("billing_accounts.id"), nullable=False, index=True
    )
    student_id: Mapped[str] = mapped_column(
        ForeignKey("students.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )


class PaymentAllocation(Base):
    """ADR-050 §3.1 — account credit applied to one invoice.

    No ``payment_id`` (the allocation consumes derived account credit),
    append-only (correction is a reversal row), ``amount > 0`` always.
    """

    __tablename__ = "payment_allocations"
    __table_args__ = (
        CheckConstraint(
            "amount > 0", name="ck_allocation_amount_positive"
        ),
        UniqueConstraint(
            "reversal_of_id", name="uq_payment_allocation_reversal"
        ),
    )
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), nullable=False, index=True
    )
    billing_account_id: Mapped[str] = mapped_column(
        ForeignKey("billing_accounts.id"), nullable=False, index=True
    )
    invoice_id: Mapped[str] = mapped_column(
        ForeignKey("invoices.id"), nullable=False, index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(36), nullable=False)
    reason: Mapped[str] = mapped_column(String(300), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    reversal_of_id: Mapped[str | None] = mapped_column(
        ForeignKey("payment_allocations.id"), nullable=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class BookSale(Base):
    """S5 (F-DP-04) — books sold on an existing enrollment contract.

    One sale is one financial obligation expressed as a BOOKS-only
    invoice. No stock and no catalogue price: the unit price is captured
    on the line. Additive ORM mirror for the shared sqlite/test schema.
    """

    __tablename__ = "book_sales"
    __table_args__ = (
        CheckConstraint(
            "total_amount >= 0", name="ck_book_sale_total_non_negative"
        ),
    )
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), nullable=False, index=True
    )
    student_id: Mapped[str] = mapped_column(String(36), nullable=False)
    enrollment_id: Mapped[str] = mapped_column(String(36), nullable=False)
    contract_id: Mapped[str] = mapped_column(String(36), nullable=False)
    invoice_id: Mapped[str] = mapped_column(String(36), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    sold_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    sold_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    items = relationship(
        "BookSaleItem", back_populates="sale", cascade="all, delete-orphan"
    )


class BookSaleItem(Base):
    """S5 — one captured sale line (product name/version/price frozen)."""

    __tablename__ = "book_sale_items"
    __table_args__ = (
        CheckConstraint("quantity >= 1", name="ck_book_sale_item_quantity"),
        CheckConstraint(
            "unit_amount >= 0 AND line_amount >= 0",
            name="ck_book_sale_item_amounts",
        ),
    )
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), nullable=False, index=True
    )
    book_sale_id: Mapped[str] = mapped_column(
        ForeignKey("book_sales.id"), nullable=False, index=True
    )
    product_entity_id: Mapped[str] = mapped_column(
        String(36), nullable=False
    )
    product_version_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True
    )
    product_name: Mapped[str] = mapped_column(String(200), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    line_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    sale = relationship("BookSale", back_populates="items")
