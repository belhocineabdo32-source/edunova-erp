from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PaymentAllocationReversed(DomainEvent):
    """ADR-050 §7 — a previously applied allocation was undone by an
    audited, append-only reversal row (``A-5``)."""

    allocation_id: str
    reversal_id: str
    tenant_id: str
    billing_account_id: str
    invoice_id: str
    amount: Decimal
    actor_id: str
    reason: str
    created_at: datetime
