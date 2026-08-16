from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.domains.program.identifiers import LevelId
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LevelUpdated(DomainEvent):
    """ADR-044 Phase 1 (Q2) — detail changes (curriculum_id/code/name/
    description/display_order/is_active). curriculum_id is the authoritative
    parent (supersedes ADR-031 §6 program_id payload)."""

    level_id: LevelId
    curriculum_id: str
    tenant_id: str
    changed: dict[str, tuple[Any, Any]] = field(default_factory=dict)
