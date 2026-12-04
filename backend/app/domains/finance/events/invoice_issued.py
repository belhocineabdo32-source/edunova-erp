from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class InvoiceIssued(DomainEvent):
    """ADR-035 §7 v1 — ratified payload. Published post-commit by the
    CreateContract handler — the legacy ``BillingService.create_contract``
    always issues the invoice pair in the same operation (production
    truth). ``number`` == ``INV-{contract_id[:8].upper()}`` (legacy
    formula, preserved). ``amount`` == ``base_amount - discount_amount +
    registration_fee``; ``balance`` starts at ``amount``."""

    invoice_id: str
    tenant_id: str
    contract_id: str
    number: str
    due_date: date
    amount: Decimal
    balance: Decimal
    status: str
    # ADR-048 (GC-1 = B) — the billing period. Both ``None`` on the legacy
    # one-shot invoice; a monthly invoice carries both.
    period_start: date | None = None
    period_end: date | None = None