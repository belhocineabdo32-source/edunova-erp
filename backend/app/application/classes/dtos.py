from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ClassDTO:
    """Ratified read model (ADR-039 §4 — ``version`` never exposed at
    the API boundary, ADR-028 P4; ``tenant_id`` carried on every DTO,
    ADR-027; ``program_id``/``academic_year_id`` identity anchors)."""

    id: str
    tenant_id: str
    program_id: str
    academic_year_id: str
    code: str
    name: str
    description: str | None = None
    capacity: int = 30
    display_order: int = 1
    is_active: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1