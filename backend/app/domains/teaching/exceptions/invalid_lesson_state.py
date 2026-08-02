from __future__ import annotations

from app.domains.shared.exceptions import InvariantViolation


class InvalidLessonStateError(InvariantViolation):
    def __init__(self, current: str, target: str) -> None:
        self.current = current
        self.target = target
        super().__init__(
            invariant="lesson_state_transition",
            detail=f"Cannot transition from {current} to {target}",
        )
