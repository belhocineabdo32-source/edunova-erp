from __future__ import annotations

from abc import abstractmethod

from app.domains.finance.aggregates.billing_account import BillingAccount
from app.domains.shared.read_repository import IReadRepository
from app.domains.shared.repository import Repository


class BillingAccountRepository(
    Repository["BillingAccount"], IReadRepository[BillingAccount, str]
):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, account: BillingAccount) -> None: ...

    @abstractmethod
    def get_by_id(self, account_id: str) -> BillingAccount | None: ...

    @abstractmethod
    def exists_by_id(self, id: str) -> bool: ...

    @abstractmethod
    def get_by_student(self, student_id: str) -> BillingAccount | None: ...

    @abstractmethod
    def update(self, account: BillingAccount) -> None: ...

    @abstractmethod
    def remove(self, account: BillingAccount) -> None: ...

    @abstractmethod
    def exists(self, **filters: object) -> bool: ...
