from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ContractCancelled(DomainEvent):
    """ADR-035 §7 v1 — ratified payload. Published post-commit by the
    CancelContract handler. Only ACTIVE contracts cancel (ADR-035 §5),
    and only when no invoice of the contract carries recorded payments
    (delete-guard COUNT probe -> ConflictError -> 409)."""

    contract_id: str
    tenant_id: str
    enrollment_id: str
    status: str