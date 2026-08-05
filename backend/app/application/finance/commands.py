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