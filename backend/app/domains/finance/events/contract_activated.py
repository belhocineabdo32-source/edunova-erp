from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ContractActivated(DomainEvent):
    """ADR-035 §7 v1 — ratified catalog member. Emitted only if a
    DRAFT->ACTIVE activation command exists ("if command exists", ADR-035
    §7) — the ratified surface creates contracts directly ACTIVE
    (production truth), so this event has no emitter in the v1 command
    surface. It stays in the frozen catalog (the freeze binds the set)."""

    contract_id: str
    tenant_id: str
    enrollment_id: str