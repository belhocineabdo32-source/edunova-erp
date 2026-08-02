from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PaymentRequestSent(DomainEvent):
    payment_request_id: str
    sent_at: datetime
