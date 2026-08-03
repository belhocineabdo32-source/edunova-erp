from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import ProgramId


@dataclass(frozen=True, kw_only=True)
class ProgramUpdated(DomainEvent):
    """ADR-031 §6 v1 — detail changes (code/name/description/display_order/
    is_active). ``changed`` maps field name -> (old_value, new_value)."""

    program_id: ProgramId
    tenant_id: str
    changed: dict[str, tuple[Any, Any]] = field(default_factory=dict)