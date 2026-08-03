from __future__ import annotations

from dataclasses import dataclass

from app.domains.program.identifiers import LevelId
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LevelDeleted(DomainEvent):
    """ADR-031 §6 v1 — published by the delete flow (reference gate at the
    repository level; R-3 → ConflictError → 409)."""

    level_id: LevelId
    program_id: str
    tenant_id: str