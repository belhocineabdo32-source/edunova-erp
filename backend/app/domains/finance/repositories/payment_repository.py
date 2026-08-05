from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.finance.entities.payment import Payment
from app.domains.finance.identifiers import PaymentId
from app.domains.shared.read_repository import IReadRepository


class PaymentRepository(IReadRepository[Payment, PaymentId], ABC):
    """Finance payment repository — tenant-scoped, commit-free (ADR-035
    §9). Payments are append-only (no update path in the ratified
    surface); the version guard still applies to any future write."""

    @abstractmethod
    def list_by_invoice(
        self, tenant_id: str, invoice_id: str
    ) -> list[Payment]: ...

    @abstractmethod
    def add(self, payment: Payment) -> None: ...