from dataclasses import dataclass
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PriceChanged(DomainEvent):
    group_id: str
    previous_monthly_price: Decimal
    new_monthly_price: Decimal
    currency: str
