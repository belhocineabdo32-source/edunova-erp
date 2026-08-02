from __future__ import annotations

from app.domains.shared import InvariantViolation


class InvalidTransitionError(InvariantViolation):
    def __init__(self, message: str = "") -> None:
        super().__init__(invariant="invalid_transition", detail=message)
