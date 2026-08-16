from __future__ import annotations

from dataclasses import dataclass

from app.domains.program.identifiers import LevelId
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LevelCreated(DomainEvent):
    """ADR-044 Phase 1 (Q2) — level created. Carries level_id +
    curriculum_id (authoritative parent — supersedes ADR-031 §6 program_id
    parent payload; governance: ADR-044 §11 Q2) + tenant_id."""

    level_id: LevelId
    curriculum_id: str
    tenant_id: str
    code: str
    name: str
    description: str | None
    display_order: int
    is_active: bool
