from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class BillingAccountOpened(DomainEvent):
    """ADR-049 §7 — a billing account exists and accepts unanchored
    payments. ``tenant_id`` is mandatory (ADR-027); no guardian identity
    is carried (ADR-037 §18.7)."""

    billing_account_id: str
    tenant_id: str
    currency: str
    label: str
