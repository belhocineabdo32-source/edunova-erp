from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class PreferredSchedule(ValueObject):
    days: tuple[str, ...]
    time_slot: str

    def __post_init__(self) -> None:
        if not self.days:
            raise ValueError("PreferredSchedule days must not be empty")
        if not self.time_slot.strip():
            raise ValueError("PreferredSchedule time_slot must not be empty")
