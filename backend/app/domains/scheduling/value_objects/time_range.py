from dataclasses import dataclass
from datetime import time

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class TimeRange(ValueObject):
    start: time
    end: time

    def __post_init__(self) -> None:
        if self.start >= self.end:
            raise ValueError("Start time must be before end time")

    @property
    def duration_minutes(self) -> int:
        return int(
            (self.end.hour - self.start.hour) * 60 + self.end.minute - self.start.minute
        )

    def overlaps_with(self, other: "TimeRange") -> bool:
        return self.start < other.end and other.start < self.end

    def __str__(self) -> str:
        return f"{self.start.isoformat(timespec='minutes')}–{self.end.isoformat(timespec='minutes')}"
