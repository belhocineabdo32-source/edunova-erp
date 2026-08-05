from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class SubjectDTO:
    """Ratified read model (ADR-036 §4 — no version exposed at the API
    boundary, ADR-028 P4; tenant_id carried on every DTO, ADR-027)."""

    id: str
    tenant_id: str
    code: str
    name: str
    description: str | None = None
    display_order: int = 1
    color: str | None = None
    icon: str | None = None
    is_active: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1