from __future__ import annotations

from dataclasses import dataclass

from app.domains.program.identifiers import LevelId
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LevelDeleted(DomainEvent):
    """ADR-044 Phase 1 (Q2) — published by the delete flow (reference gate at
    the repository level; R-3 → ConflictError → 409). curriculum_id is the
    authoritative parent payload."""

    level_id: LevelId
    curriculum_id: str
    tenant_id: str
