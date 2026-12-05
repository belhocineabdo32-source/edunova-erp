from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

# BCMP-008 Finance schemas (ADR-035 §4/§5) + BCMP-014 refunds (ADR-040 §13).
#
# * ``tenant_id`` is written by the server from the ambient ICurrentUser
#   (ADR-027) — never accepted from the client.
# * The ``version`` ConcurrencyToken is never exposed at the API boundary
#   (ADR-028 P4; attendance/admission/assessment precedent).
# * Ratified shapes only: no billing accounts, no cash sessions, no
#   ledger, no payment requests, no credit transfers (ADR-035 §3/§11 —
#   rejected vocabulary, zero production evidence); REFUNDS are ratified
#   by ADR-040/BCMP-014 as the money-out AR fact (refund create/
#   response below — recording only, RT-4).
# * Amounts are Numeric(12,2) parity (legacy production types).


class ContractCreate(BaseModel):
    """Ratified create payload (ADR-035 §5) — legacy ContractCreate
    parity (currency defaults to DZD; discount/fee default to 0;
    total = base - discount + fee must be >= 0)."""

    model_config = ConfigDict(extra="forbid")

    enrollment_id: str
    currency: str = Field(default="DZD", max_length=10)
    base_amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    discount_amount: Decimal = Field(
        default=Decimal(0), ge=0, max_digits=12, decimal_places=2
    )
    registration_fee: Decimal = Field(
        default=Decimal(0), ge=0, max_digits=12, decimal_places=2
    )
    due_date: date
    # ADR-048 (GC-1 = B) — optional explicit monthly fee. When present the
    # contract is billed monthly and `base_amount` keeps its legacy meaning
    # (the contract total, Q7). When absent the legacy one-shot applies.
    monthly_amount: Decimal | None = Field(
        default=None, ge=0, max_digits=12, decimal_places=2
    )
    # P2 (GC-8, bounded) — required when ``discount_amount > 0``. The
    # actor is never accepted from the client: it is taken from the
    # ambient identity (ADR-027).
    discount_reason: str | None = Field(default=None, max_length=300)


class PaymentCreate(BaseModel):
    """Ratified payment payload (ADR-035 §5) — amount must not exceed the
    invoice balance; method is a ``paymentmethod`` label verbatim."""

    model_config = ConfigDict(extra="forbid")

    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    method: str = Field(pattern="^(CASH|CHEQUE|CARD|BANK_TRANSFER|ONLINE|WALLET)$")
    reference: str | None = Field(default=None, max_length=100)


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    invoice_id: str
    amount: Decimal
    method: str
    reference: str | None = None
    paid_at: datetime | None = None


class RefundCreate(BaseModel):
    """BCMP-014 ratified create payload (ADR-040 §13) — records the
    refund fact. ``invoice_id`` anchors the refund; the contract is
    derived from the invoice (single anchor, no drift). ``reason`` is
    required free text (RT-3 — audit-integrity under A-9; no taxonomy,
    no enum). ``idempotency_key`` is the A-7 dedup surface (replay
    returns the existing record — 200). ``return_method`` /
    ``external_reference`` are RT-4 data-only recordings — EduNova
    never executes money movement. No client ``tenant_id`` (ADR-027)."""

    model_config = ConfigDict(extra="forbid")

    invoice_id: str
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    reason: str = Field(max_length=500)
    idempotency_key: str = Field(max_length=64)
    return_method: str | None = Field(default=None, max_length=20)
    external_reference: str | None = Field(default=None, max_length=100)


class RefundResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    contract_id: str
    invoice_id: str
    payment_id: str | None = None
    amount: Decimal
    reason: str
    status: str
    return_method: str | None = None
    external_reference: str | None = None
    created_at: datetime | None = None


class InvoiceLineResponse(BaseModel):
    """P2 — one money component of an invoice (BR-FIN-007)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    invoice_id: str
    line_type: str
    description: str | None = None
    amount: Decimal
    created_at: datetime | None = None


class InvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    contract_id: str
    number: str
    due_date: date
    amount: Decimal
    balance: Decimal
    status: str
    created_at: datetime | None = None
    payments: list[PaymentResponse] = []
    # ADR-048 — the billing period; both null on the legacy one-shot.
    period_start: date | None = None
    period_end: date | None = None
    # P2 — the money components; their sum equals ``amount``.
    lines: list[InvoiceLineResponse] = []


class ContractResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    enrollment_id: str
    currency: str
    base_amount: Decimal
    discount_amount: Decimal
    registration_fee: Decimal
    status: str
    created_at: datetime | None = None
    invoices: list[InvoiceResponse] = []
    # ADR-048 — the explicit monthly fee; null on legacy contracts.
    monthly_amount: Decimal | None = None
    # P2 — the audited discount; null on legacy rows.
    discount_reason: str | None = None
    discount_actor_id: str | None = None


class StudentAccountResponse(BaseModel):
    """ACT-11 read model — the per-contract money roll-up (GET
    /finance/student-accounts).

    Three figures, all of which the caller could already assemble from
    ``GET /finance/contracts``: ``total_amount`` (base - discount + fee),
    ``paid_amount`` and ``remaining_amount``.

    Note what is NOT here, and may not be added without a fresh
    authorization: no ``due_date`` and nothing derived from one — an
    overdue, ageing or delinquency figure is blocked by GD-1 (GOV-04); no
    line-item breakdown (BR-FIN-007, NOT_DECIDED); no payer (E-14); and no
    financial status, because UNPAID/PARTIALLY_PAID/PAID is a client
    presentation derivation, not a field this frozen context owns."""

    model_config = ConfigDict(from_attributes=True)

    contract_id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    enrollment_id: str
    currency: str
    contract_status: str
    total_amount: Decimal
    paid_amount: Decimal
    remaining_amount: Decimal
    # The invoice a payment is recorded against (the contract's most
    # recent); null when the contract has no invoice.
    invoice_id: str | None = None
    invoice_balance: Decimal | None = None
    created_at: datetime | None = None


class BillingPeriodIssueRequest(BaseModel):
    """ADR-048 (GC-1 = B) — issuance options. ``dry_run`` (BQ-6) previews
    without writing. No client ``tenant_id`` (ADR-027)."""

    model_config = ConfigDict(extra="forbid")

    dry_run: bool = False


class BillingPeriodPreviewResponse(BaseModel):
    """ADR-048 — one would-be invoice in a ``dry_run`` preview."""

    model_config = ConfigDict(from_attributes=True)

    contract_id: str
    number: str
    amount: Decimal
    due_date: date
    period_start: date
    period_end: date


class BillingPeriodResponse(BaseModel):
    """ADR-048 — the outcome of ``IssuePeriodInvoices``.

    ``invoices`` is populated on a fresh run; ``preview`` on ``dry_run``.
    ``skipped_*`` is always populated.
    """

    model_config = ConfigDict(from_attributes=True)

    period: str
    period_start: date
    period_end: date
    dry_run: bool
    issued: int
    skipped_existing: int
    skipped_not_active: int
    invoices: list[InvoiceResponse] = []
    preview: list[BillingPeriodPreviewResponse] = []