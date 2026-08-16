from __future__ import annotations

from dataclasses import dataclass

from app.domains.program.identifiers import CurriculumId
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class CurriculumDeleted(DomainEvent):
    """ADR-044 Phase 1 (Q1) — published by the delete flow (reference gate
    at the repository level: a curriculum with levels cannot be deleted)."""

    curriculum_id: CurriculumId
    program_id: str
    tenant_id: str
