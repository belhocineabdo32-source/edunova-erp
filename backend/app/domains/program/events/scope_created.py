from __future__ import annotations

from dataclasses import dataclass

from app.domains.program.identifiers import ScopeId
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ScopeCreated(DomainEvent):
    """ADR-044 Phase 1 (Q3) — scope created. Carries scope_id + level_id
    (parent identity) + tenant_id."""

    scope_id: ScopeId
    level_id: str
    tenant_id: str
    code: str
    name: str
    description: str | None
    display_order: int
    is_active: bool
