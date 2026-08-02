from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared import ValueObject


@dataclass(frozen=True, kw_only=True)
class TeacherComment(ValueObject):
    text: str

    def __post_init__(self) -> None:
        if not self.text.strip():
            raise ValueError("TeacherComment cannot be empty")
