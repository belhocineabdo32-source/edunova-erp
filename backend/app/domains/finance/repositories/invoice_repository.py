from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.finance.entities.invoice import Invoice
from app.domains.finance.identifiers import InvoiceId
from app.domains.shared.read_repository import IReadRepository


class InvoiceRepository(IReadRepository[Invoice, InvoiceId], ABC):
    """Finance invoice repository — tenant-scoped, commit-free,
    version-guarded (ADR-035 §9; ADR-028 P4)."""

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[Invoice]: ...

    @abstractmethod
    def list_by_contract(
        self, tenant_id: str, contract_id: str
    ) -> list[Invoice]: ...

    @abstractmethod
    def add(self, invoice: Invoice) -> None: ...

    @abstractmethod
    def update(self, invoice: Invoice) -> None: ...