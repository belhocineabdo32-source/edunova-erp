from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.finance.entities.payment_allocation import PaymentAllocation
from app.domains.finance.identifiers import PaymentAllocationId
from app.domains.shared.read_repository import IReadRepository


class PaymentAllocationRepository(
    IReadRepository[PaymentAllocation, PaymentAllocationId], ABC
):
    """Allocation repository (ADR-050) — tenant-scoped, commit-free,
    add-only. An allocation is an audited fact: there is no update and no
    delete path; correction is a reversing row (``A-5``)."""

    @abstractmethod
    def list_by_account(
        self, tenant_id: str, billing_account_id: str
    ) -> list[PaymentAllocation]: ...

    @abstractmethod
    def find_reversal_of(
        self, tenant_id: str, allocation_id: str
    ) -> PaymentAllocation | None: ...

    @abstractmethod
    def add(self, allocation: PaymentAllocation) -> None: ...
