from __future__ import annotations

from app.domains.shared.value_object import ValueObject


class LateMinutes(ValueObject):
    minutes: int

    def __init__(self, minutes: int) -> None:
        if minutes < 1:
            raise ValueError(f"LateMinutes must be positive, got {minutes}")
        object.__setattr__(self, "minutes", minutes)
