from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class BillingAccountClosed(DomainEvent):
    """ADR-049 §7 — CLOSED is terminal (ADR-049 §5). Emitted only when
    the derived credit is zero (``I-6``)."""

    billing_account_id: str
    tenant_id: str
    closed_at: datetime
