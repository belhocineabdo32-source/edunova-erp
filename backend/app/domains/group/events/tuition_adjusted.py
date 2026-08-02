from dataclasses import dataclass
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class TuitionAdjusted(DomainEvent):
    group_id: str
    amount: Decimal
    currency: str
