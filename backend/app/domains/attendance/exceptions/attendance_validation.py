from __future__ import annotations

from app.domains.shared.exceptions import InvariantViolation


class AttendanceValidationError(InvariantViolation):
    def __init__(self, field: str, message: str) -> None:
        super().__init__(invariant=f"attendance_validation_{field}", detail=message)
