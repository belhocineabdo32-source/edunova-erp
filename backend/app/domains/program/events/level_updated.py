from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.domains.program.identifiers import LevelId
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LevelUpdated(DomainEvent):
    """ADR-031 §6 v1 — detail changes (program_id/code/name/description/
    display_order/is_active)."""

    level_id: LevelId
    program_id: str
    tenant_id: str
    changed: dict[str, tuple[Any, Any]] = field(default_factory=dict)