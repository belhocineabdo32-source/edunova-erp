from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PaymentAllocated(DomainEvent):
    """ADR-050 §7 — account credit was applied to one invoice.

    The event name collides with a stale row in
    ``governance/DOMAIN_EVENT_CATALOG.md`` (a payment-request payload that
    was never implemented). That legacy row is NOT reused: this payload
    is the ratified one (``F2-Q6``).
    """

    allocation_id: str
    tenant_id: str
    billing_account_id: str
    invoice_id: str
    amount: Decimal
    actor_id: str
    reason: str
    created_at: datetime
