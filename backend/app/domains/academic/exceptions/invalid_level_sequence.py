from __future__ import annotations

from app.domains.academic.value_objects.level_code import LevelCode


class InvalidLevelSequenceError(Exception):
    def __init__(self, message: str, code: LevelCode | None = None) -> None:
        self.code = code
        super().__init__(message)
