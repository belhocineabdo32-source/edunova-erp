from __future__ import annotations

from decimal import Decimal

from app.domains.finance.value_objects.invoice_status import InvoiceStatus
from app.domains.finance.value_objects.money import Money


class RefundPolicy:
    def can_refund(self, status: InvoiceStatus) -> bool:
        return status in {InvoiceStatus.PAID, InvoiceStatus.PARTIALLY_PAID}

    def calculate_full_refund(self, total_paid: Money) -> Money:
        return total_paid

    def calculate_partial_refund(
        self, total_paid: Money, completion_percentage: Decimal
    ) -> Money:
        if not 0 <= completion_percentage <= 1:
            raise ValueError(
                f"Completion percentage must be between 0 and 1, got {completion_percentage}"
            )
        return total_paid * (1 - completion_percentage)
