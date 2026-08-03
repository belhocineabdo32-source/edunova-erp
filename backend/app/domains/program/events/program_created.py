from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import ProgramId


@dataclass(frozen=True, kw_only=True)
class ProgramCreated(DomainEvent):
    """ADR-031 §6 v1 — ratified payload (program_id + tenant_id ambient
    context; ADR-029 §7.3 analog). No fabricated concepts: boolean is_active
    is the only state field."""

    program_id: ProgramId
    tenant_id: str
    code: str
    name: str
    description: str | None
    display_order: int
    is_active: bool