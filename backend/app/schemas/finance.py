from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

# BCMP-008 Finance schemas (ADR-035 §4/§5).
#
# * ``tenant_id`` is written by the server from the ambient ICurrentUser
#   (ADR-027) — never accepted from the client.
# * The ``version`` ConcurrencyToken is never exposed at the API boundary
#   (ADR-028 P4; attendance/admission/assessment precedent).
# * Ratified shapes only: no billing accounts, no cash sessions, no
#   ledger, no refunds, no payment requests, no credit transfers
#   (ADR-035 §3/§11 — rejected vocabulary, zero production evidence).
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