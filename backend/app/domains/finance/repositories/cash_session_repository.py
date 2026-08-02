from __future__ import annotations

from abc import abstractmethod

from app.domains.finance.aggregates.cash_session import CashSession
from app.domains.shared.read_repository import IReadRepository
from app.domains.shared.repository import Repository


class CashSessionRepository(
    Repository["CashSession"], IReadRepository[CashSession, str]
):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, session: CashSession) -> None: ...

    @abstractmethod
    def get_by_id(self, session_id: str) -> CashSession | None: ...

    @abstractmethod
    def exists_by_id(self, id: str) -> bool: ...

    @abstractmethod
    def get_active_by_cashier(self, cashier_id: str) -> CashSession | None: ...

    @abstractmethod
    def update(self, session: CashSession) -> None: ...

    @abstractmethod
    def remove(self, session: CashSession) -> None: ...

    @abstractmethod
    def exists(self, **filters: object) -> bool: ...
