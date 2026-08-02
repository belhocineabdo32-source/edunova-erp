from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone


@dataclass(frozen=True, kw_only=True)
class EffectivePeriod:
    effective_from: date
    effective_to: date | None = None

    def is_active_on(self, target_date: date) -> bool:
        if target_date < self.effective_from:
            return False
        return not (self.effective_to is not None and target_date >= self.effective_to)

    def is_current(self, today: date | None = None) -> bool:
        reference = today or datetime.now(timezone.utc).date()
        return self.is_active_on(reference)

    def overlaps_with(self, other: EffectivePeriod) -> bool:
        if self.effective_to is None:
            return other.effective_to is None or other.effective_to > self.effective_from
        if other.effective_to is None:
            return self.effective_to > other.effective_from
        return self.effective_from < other.effective_to and other.effective_from < self.effective_to

    def __str__(self) -> str:
        end = str(self.effective_to) if self.effective_to else "∞"
        return f"[{self.effective_from} → {end})"
