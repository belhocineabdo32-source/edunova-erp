from __future__ import annotations

from app.domains.shared.exceptions import InvariantViolation


class InvalidAttendanceStateError(InvariantViolation):
    def __init__(self, message: str) -> None:
        super().__init__(invariant="attendance_state", detail=message)
