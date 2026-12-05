from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class BillingAccountPaymentRecorded(DomainEvent):
    """ADR-049 §7 — money entered a billing account and changed NO
    invoice balance (``I-2``).

    Deliberately a separate event: ``PaymentRecorded`` carries a
    mandatory ``invoice_id`` (ADR-035 §7); widening it would change an
    existing contract. This is additive and breaks no consumer
    (``PaymentRecordedConsumer`` stays disabled — ADR-049 §7).
    """

    payment_id: str
    billing_account_id: str
    tenant_id: str
    amount: Decimal
    method: str
    reference: str | None
    paid_at: datetime
