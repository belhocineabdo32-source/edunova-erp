from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.domains.program.identifiers import CurriculumId
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class CurriculumUpdated(DomainEvent):
    """ADR-044 Phase 1 (Q1) — detail changes (code/name/description/
    display_order/is_active)."""

    curriculum_id: CurriculumId
    program_id: str
    tenant_id: str
    changed: dict[str, tuple[Any, Any]] = field(default_factory=dict)
