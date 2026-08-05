from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class InvoiceSettled(DomainEvent):
    """ADR-035 §7 v1 — ratified payload. Published post-commit by the
    RecordPayment handler when an invoice's balance reaches zero
    (``invoicestatus`` -> PAID — production truth: legacy
    ``BillingService.record_payment`` flips PAID exactly when
    balance == 0)."""

    invoice_id: str
    tenant_id: str
    contract_id: str
    number: str
    amount: Decimal
    balance: Decimal
    status: str