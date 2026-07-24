from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True)
class ProgramArchived:
    program_id: str
    occurred_on: datetime = field(default_factory=lambda: datetime.now(UTC))
