from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.finance.entities.financial_contract import FinancialContract
from app.domains.finance.identifiers import FinancialContractId
from app.domains.shared.read_repository import IReadRepository


class FinancialContractRepository(
    IReadRepository[FinancialContract, FinancialContractId], ABC
):
    """Finance contract repository — tenant-scoped, commit-free,
    version-guarded (ADR-035 §9; ADR-028 P4)."""

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[FinancialContract]: ...

    @abstractmethod
    def find_by_enrollment(
        self, tenant_id: str, enrollment_id: str
    ) -> FinancialContract | None: ...

    @abstractmethod
    def add(self, contract: FinancialContract) -> None: ...

    @abstractmethod
    def update(self, contract: FinancialContract) -> None: ...