from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PaymentRecorded(DomainEvent):
    """ADR-035 §7 — ratified payload. Published post-commit by the
    RecordPayment handler. ``method`` is the ``paymentmethod`` label
    verbatim; ``reference`` is the optional external reference (nullable
    in the production table).

    Event Contract v2 (I-002): added payload field ``enrollment_id``
    is a non-breaking minor bump (event_version 1 -> 2). The
    enrollment correlation identity is resolved from the
    Invoice -> FinancialContract -> enrollment_id chain at emission
    time (DOMAIN_EVENT_CATALOG alignment)."""

    payment_id: str
    tenant_id: str
    invoice_id: str
    enrollment_id: str
    amount: Decimal
    method: str
    reference: str | None
    paid_at: datetime
    event_version: int = 2