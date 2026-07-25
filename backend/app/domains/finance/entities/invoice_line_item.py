from __future__ import annotations

from dataclasses import dataclass

from app.domains.finance.value_objects.fee_type import FeeType
from app.domains.finance.value_objects.money import Money


@dataclass
class InvoiceLineItem:
    description: str
    fee_type: FeeType
    amount: Money
    quantity: int = 1

    @property
    def total(self) -> Money:
        return self.amount * self.quantity
