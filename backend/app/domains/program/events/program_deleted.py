from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import ProgramId


@dataclass(frozen=True, kw_only=True)
class ProgramDeleted(DomainEvent):
    """ADR-031 §6 v1 — published by the delete flow (reference guard at the
    repository level; R-3 → ConflictError → 409)."""

    program_id: ProgramId
    tenant_id: str