from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class PriceChanged:
    group_id: str
    previous_monthly_price: Decimal
    new_monthly_price: Decimal
    currency: str
