from __future__ import annotations

from app.domains.shared.value_object import ValueObject


class AbsenceReason(ValueObject):
    reason: str

    def __init__(self, reason: str) -> None:
        if not reason or not reason.strip():
            raise ValueError("AbsenceReason must be non-empty")
        object.__setattr__(self, "reason", reason.strip())
