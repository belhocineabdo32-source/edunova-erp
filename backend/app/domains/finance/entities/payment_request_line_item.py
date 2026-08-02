from __future__ import annotations

from dataclasses import dataclass

from app.domains.finance.value_objects.fee_type import FeeType
from app.domains.finance.value_objects.money import Money
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class PaymentRequestLineItem(Entity[str]):
    fee_type: FeeType
    description: str
    amount: Money
    quantity: int = 1
