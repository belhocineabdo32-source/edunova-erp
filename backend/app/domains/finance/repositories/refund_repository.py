from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.finance.entities.refund import Refund
from app.domains.finance.identifiers import RefundId
from app.domains.shared.read_repository import IReadRepository


class RefundRepository(IReadRepository[Refund, RefundId], ABC):
    """Refund repository (ADR-040 §15) — tenant-scoped, commit-free,
    add-only (refunds are immutable facts: no update/delete path is
    ratified — A-5/A-6 discipline extended to refunds).

    ``version`` is present per ADR-040 §7; because no mutation surface
    exists, the stale-update invariant (A-8) holds vacuously — any
    future ratified mutation would require a version guard exactly like
    the certified finance repositories (ADR-035 §9 P4)."""

    @abstractmethod
    def list_by_invoice(
        self, tenant_id: str, invoice_id: str
    ) -> list[Refund]: ...

    @abstractmethod
    def list_by_contract(
        self, tenant_id: str, contract_id: str
    ) -> list[Refund]: ...

    @abstractmethod
    def find_by_idempotency_key(
        self, tenant_id: str, idempotency_key: str
    ) -> Refund | None: ...

    @abstractmethod
    def add(self, refund: Refund) -> None: ...
