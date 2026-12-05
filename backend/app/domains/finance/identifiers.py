from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class FinancialContractId(Identifier[str]):
    """Strongly typed financial-contract identifier (ADR-035 §4).

    Local subclass of the Shared Kernel ``Identifier`` (ADR-024) — zero
    Shared Kernel changes (ADR-031/032/033/034 precedent).
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "FinancialContractId")
        super().__init__(value)


class InvoiceId(Identifier[str]):
    """Strongly typed invoice identifier (ADR-035 §4)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "InvoiceId")
        super().__init__(value)


class PaymentId(Identifier[str]):
    """Strongly typed payment identifier (ADR-035 §4)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "PaymentId")
        super().__init__(value)


class RefundId(Identifier[str]):
    """Strongly typed refund identifier (ADR-040 §7)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "RefundId")
        super().__init__(value)


class BillingAccountId(Identifier[str]):
    """Strongly typed billing-account identifier (ADR-049 §3.1)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "BillingAccountId")
        super().__init__(value)


class PaymentAllocationId(Identifier[str]):
    """Strongly typed payment-allocation identifier (ADR-050 §3.1)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "PaymentAllocationId")
        super().__init__(value)


class BookSaleId(Identifier[str]):
    """Strongly typed book-sale identifier (S5 / F-DP-04)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "BookSaleId")
        super().__init__(value)