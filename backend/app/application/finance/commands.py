from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.application.command import Command


@dataclass(frozen=True)
class CreateContractCommand(Command):
    """Ratified command (ADR-035 §5) — POST /finance/contracts.

    Tenant comes from the ambient ICurrentUser (ADR-027). The enrollment
    same-tenant existence probe runs in ``_FinanceReferenceValidator``
    (ADR-035 §6 — parity 404); a contract already exists for the
    enrollment -> CONFLICT 409 (legacy ``ContractAlreadyExistsException``
    parity). One contract per enrollment; the invoice pair is issued in
    the same aggregate operation (legacy production truth)."""

    tenant_id: str
    enrollment_id: str
    currency: str
    base_amount: Decimal
    discount_amount: Decimal
    registration_fee: Decimal
    due_date: date
    # ADR-048 (GC-1 = B) — optional explicit monthly fee. When present the
    # command issues the pro-rated first period instead of the legacy
    # one-shot invoice; when absent the legacy behaviour is unchanged.
    monthly_amount: Decimal | None = None
    # P2 (GC-8, bounded) — recorded when a discount is applied; the actor
    # comes from the ambient identity, never from the client.
    discount_reason: str | None = None
    discount_actor_id: str | None = None


@dataclass(frozen=True)
class IssuePeriodInvoicesCommand(Command):
    """ADR-048 (GC-1 = B) — POST /finance/billing-periods/{period}/invoices.

    Idempotent monthly issuance: one invoice per (contract, period_start)
    for every ACTIVE contract of the tenant that carries a monthly amount.
    ``period`` is ``YYYY-MM`` (calendar month — Q1). ``dry_run`` returns
    the same summary without writing (BQ-6). Tenant comes from the ambient
    ICurrentUser (ADR-027); Finance never writes enrollments (ADR-035 §6)
    and never reads attendance (Q2).
    """

    tenant_id: str
    period: str
    dry_run: bool = False


@dataclass(frozen=True)
class CancelContractCommand(Command):
    """Ratified command (ADR-035 §5) — POST /finance/contracts/{id}/cancel.

    ACTIVE -> CANCELLED — TERMINAL. Guarded at the application layer
    (delete guard, ADR-035 §9): a contract whose invoices carry recorded
    payments cannot be cancelled (raw COUNT probe -> ConflictError ->
    409)."""

    tenant_id: str
    contract_id: str


@dataclass(frozen=True)
class RecordPaymentCommand(Command):
    """Ratified command (ADR-035 §5) — POST /finance/invoices/{id}/payments.

    Records a payment against an invoice: payment amount must not exceed
    the invoice balance (legacy ``PaymentAmountException`` parity ->
    VALIDATION 400); balance reduces; status flips PAID exactly when
    balance == 0 (InvoiceSettled emitted)."""

    tenant_id: str
    invoice_id: str
    amount: Decimal
    method: str
    reference: str | None = None


@dataclass(frozen=True)
class CreateRefundCommand(Command):
    """Ratified command (ADR-040 §11) — POST /finance/refunds.

    Records a refund fact against an invoice of the tenant's ACTIVE
    contract. Tenant comes from the ambient ICurrentUser (ADR-027).
    Invariants enforced at the handler: A-2 amount <= refundable
    (refundable = SUM(payments) - SUM(prior refunds) per invoice —
    RT-1); zero-payment invoices have refundable = 0 (ADR-040 §9 —
    NOT SUPPORTED -> VALIDATION 400); idempotency-key replay returns
    the existing record (A-7); refunds only on ACTIVE contracts
    (ADR-040 §10 — post-cancel refunds NOT SUPPORTED).

    ``payment_id`` is optional: when present it must name a payment of
    the same invoice and narrows the cap to that payment's remaining
    refundable (amount - its prior refunds). S7 adds the closed-set
    ``reason_code`` and the ``created_by`` API identity."""

    tenant_id: str
    invoice_id: str
    amount: Decimal
    reason: str
    idempotency_key: str
    reason_code: str | None = None
    payment_id: str | None = None
    created_by: str | None = None
    return_method: str | None = None
    external_reference: str | None = None


@dataclass(frozen=True)
class CreateBillingAccountCommand(Command):
    """ADR-049 §3.1 — open a collection account.

    ``label`` is human text; ``currency`` is the account currency that
    must match every invoice it later settles (``I-4``). Members are
    students, validated same-tenant at the reference boundary.
    """

    tenant_id: str
    label: str
    currency: str = "DZD"
    member_student_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class AddBillingAccountMemberCommand(Command):
    tenant_id: str
    billing_account_id: str
    student_id: str


@dataclass(frozen=True)
class RemoveBillingAccountMemberCommand(Command):
    tenant_id: str
    billing_account_id: str
    student_id: str


@dataclass(frozen=True)
class CloseBillingAccountCommand(Command):
    tenant_id: str
    billing_account_id: str


@dataclass(frozen=True)
class RecordAccountPaymentCommand(Command):
    """ADR-049 §3.3 — money enters the account; no invoice moves."""

    tenant_id: str
    billing_account_id: str
    amount: Decimal
    method: str
    reference: str | None = None


@dataclass(frozen=True)
class AllocatePaymentCommand(Command):
    """ADR-050 — apply confirmed account credit to one invoice."""

    tenant_id: str
    billing_account_id: str
    invoice_id: str
    amount: Decimal
    actor_id: str
    reason: str


@dataclass(frozen=True)
class ReverseAllocationCommand(Command):
    """ADR-050 ``A-5`` — append an audited reversing row."""

    tenant_id: str
    allocation_id: str
    actor_id: str
    reason: str


@dataclass(frozen=True)
class BookSaleItemInput:
    """S5 — one sale line as submitted: the unit price is the sale price."""

    product_entity_id: str
    quantity: int
    unit_amount: Decimal


@dataclass(frozen=True)
class RecordBookSaleCommand(Command):
    """S5 (F-DP-04) — POST /finance/book-sales.

    Records books sold to a student on their existing enrollment contract.
    The enrollment must have an ACTIVE contract (else 409); every product
    must resolve to a current version of the enrollment group's level
    (else 422). The unit price comes from the request and is captured on
    the sale; no catalogue price is read.
    """

    tenant_id: str
    enrollment_id: str
    items: tuple[BookSaleItemInput, ...]
    sold_by: str | None = None