from __future__ import annotations

from dataclasses import dataclass

from app.domains.program.identifiers import CurriculumId
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class CurriculumCreated(DomainEvent):
    """ADR-044 Phase 1 (Q1) — curriculum created. Carries curriculum_id +
    program_id (parent identity) + tenant_id."""

    curriculum_id: CurriculumId
    program_id: str
    tenant_id: str
    code: str
    name: str
    description: str | None
    display_order: int
    is_active: bool
