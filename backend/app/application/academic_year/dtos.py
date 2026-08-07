from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class AcademicYearDTO:
    """Ratified read model (ADR-038 §4 — no version exposed at the API
    boundary, ADR-028 P4; tenant_id carried on every DTO, ADR-027)."""

    id: str
    tenant_id: str
    name: str
    start_date: date
    end_date: date
    status: str = "PLANNED"
    is_current: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1