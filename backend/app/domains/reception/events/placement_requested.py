from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True)
class PlacementRequested:
    admission_id: str
    school_id: str
    lead_id: str
    selected_programs: tuple[str, ...]
    occurred_on: datetime = field(default_factory=lambda: datetime.now(UTC))
