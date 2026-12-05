from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.finance.entities.book_sale import BookSale
from app.domains.finance.identifiers import BookSaleId
from app.domains.shared.read_repository import IReadRepository


class BookSaleRepository(IReadRepository[BookSale, BookSaleId], ABC):
    """S5 — tenant-scoped, commit-free, add-only book-sale repository.

    A book sale is an immutable financial fact: no update/delete path is
    ratified. Lines are written with their sale in the same transaction.
    """

    @abstractmethod
    def list_by_tenant(
        self, tenant_id: str, enrollment_id: str | None = None
    ) -> list[BookSale]: ...

    @abstractmethod
    def list_by_contract(
        self, tenant_id: str, contract_id: str
    ) -> list[BookSale]: ...

    @abstractmethod
    def add(self, sale: BookSale) -> None: ...
