from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal

from app.domains.finance.entities.billing_account import BillingAccount
from app.domains.finance.identifiers import BillingAccountId
from app.domains.shared.read_repository import IReadRepository


class BillingAccountRepository(
    IReadRepository[BillingAccount, BillingAccountId], ABC
):
    """Billing account repository (ADR-049 §3) — tenant-scoped,
    commit-free, version-guarded on the account row.

    Members are rows in ``billing_account_members``; they are managed
    through this port without loading or versioning the aggregate
    (membership does not change the account lifecycle).
    """

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[BillingAccount]: ...

    @abstractmethod
    def add(self, account: BillingAccount) -> None: ...

    @abstractmethod
    def update(self, account: BillingAccount) -> None: ...

    @abstractmethod
    def list_members(
        self, tenant_id: str, billing_account_id: str
    ) -> list[str]: ...

    @abstractmethod
    def add_member(
        self, tenant_id: str, billing_account_id: str, student_id: str
    ) -> None: ...

    @abstractmethod
    def remove_member(
        self, tenant_id: str, billing_account_id: str, student_id: str
    ) -> bool: ...

    @abstractmethod
    def has_member(
        self, tenant_id: str, billing_account_id: str, student_id: str
    ) -> bool: ...

    @abstractmethod
    def derived_credit(
        self, tenant_id: str, billing_account_id: str
    ) -> Decimal:
        """ADR-049 §3.4 — ``Σ payments − Σ refunds − Σ allocations
        + Σ allocations reversed``; never stored."""
        ...

    @abstractmethod
    def lock(self, billing_account_id: str) -> None:
        """Take the row lock that serializes concurrent allocations of
        the same account (``SELECT … FOR UPDATE`` on PostgreSQL; a no-op
        on SQLite)."""
        ...
