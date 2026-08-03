from __future__ import annotations

from dataclasses import dataclass

from app.domains.program.identifiers import LevelId
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LevelCreated(DomainEvent):
    """ADR-031 §6 v1 — level created. Carries level_id + program_id (parent
    identity) + tenant_id (ADR-029 §7.3 analog)."""

    level_id: LevelId
    program_id: str
    tenant_id: str
    code: str
    name: str
    description: str | None
    display_order: int
    is_active: bool