from __future__ import annotations

from dataclasses import dataclass

from app.domains.program.identifiers import ScopeId
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ScopeDeleted(DomainEvent):
    """ADR-044 Phase 1 (Q3) — published by the delete flow (no reference
    gate needed: scopes have no children)."""

    scope_id: ScopeId
    level_id: str
    tenant_id: str
