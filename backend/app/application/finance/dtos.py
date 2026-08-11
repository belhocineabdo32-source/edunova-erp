from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from app.domains.finance.value_objects.contract_status import ContractStatus
from app.domains.finance.value_objects.invoice_status import InvoiceStatus
from app.domains.finance.value_objects.payment_method import PaymentMethod


@dataclass(frozen=True)
class ContractDTO:
    """Ratified read model (ADR-035 §4 — no version exposed at the API
    boundary, ADR-028 P4; tenant_id carried on every DTO, ADR-027).
    Carries the contract's invoices (``invoices``) — legacy
    ContractResponse parity."""

    id: str
    tenant_id: str
    enrollment_id: str
    currency: str
    base_amount: Decimal
    discount_amount: Decimal
    registration_fee: Decimal
    status: ContractStatus
    created_at: datetime | None = None
    version: int = 1
    invoices: tuple["InvoiceDTO", ...] = ()


@dataclass(frozen=True)
class InvoiceDTO:
    """Ratified read model (ADR-035 §4) — carries the recorded payments
    (``payments``)."""

    id: str
    tenant_id: str
    contract_id: str
    number: str
    due_date: date
    amount: Decimal
    balance: Decimal
    status: InvoiceStatus
    created_at: datetime | None = None
    version: int = 1
    payments: tuple["PaymentDTO", ...] = ()


@dataclass(frozen=True)
class PaymentDTO:
    """Ratified read model (ADR-035 §4)."""

    id: str
    tenant_id: str
    invoice_id: str
    amount: Decimal
    method: PaymentMethod
    reference: str | None = None
    paid_at: datetime | None = None


@dataclass(frozen=True)
class RefundDTO:
    """Ratified read model (ADR-040 §13 — no version exposed at the API
    boundary, ADR-028 P4; tenant_id carried, ADR-027)."""

    id: str
    tenant_id: str
    contract_id: str
    invoice_id: str
    amount: Decimal
    reason: str
    status: str
    payment_id: str | None = None
    return_method: str | None = None
    external_reference: str | None = None
    created_at: datetime | None = None


@dataclass(frozen=True)
class CreateRefundResult:
    """CreateRefund outcome — carries the ``replayed`` flag so the API
    can answer 200 (idempotency-key replay, ADR-040 §13) vs 201."""

    dto: RefundDTO
    replayed: bool