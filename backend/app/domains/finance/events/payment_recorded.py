from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PaymentRecorded(DomainEvent):
    """ADR-035 §7 v1 — ratified payload. Published post-commit by the
    RecordPayment handler. ``method`` is the ``paymentmethod`` label
    verbatim; ``reference`` is the optional external reference (nullable
    in the production table)."""

    payment_id: str
    tenant_id: str
    invoice_id: str
    amount: Decimal
    method: str
    reference: str | None
    paid_at: datetime