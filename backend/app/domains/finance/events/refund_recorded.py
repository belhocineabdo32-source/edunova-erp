from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class RefundRecorded(DomainEvent):
    """ADR-040 §12 — the single new v1.1 event (no CRUD symmetry).

    Business reason: money returned to the customer is a financially
    significant fact (audit consumers, reporting, cancellation-guard
    visibility). Tenant-aware, published post-commit by the
    CreateRefund handler, catalog-only — identical discipline to the
    certified finance events (ADR-035 §7). ``status`` is the single
    ratified token ``RECORDED`` (RT-2 single-step: no Approve/Complete
    events exist). ``method``/``reference`` are data-only recordings
    (RT-4 — EduNova never executes money movement)."""

    refund_id: str
    tenant_id: str
    contract_id: str
    invoice_id: str
    payment_id: str | None
    amount: Decimal
    reason: str
    status: str
    reason_code: str | None = None
    created_by: str | None = None
    return_method: str | None
    external_reference: str | None
    idempotency_key: str
    created_at: datetime
