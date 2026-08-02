from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class DesiredProgram(ValueObject):
    program_code: str
    program_name: str

    def __post_init__(self) -> None:
        if not self.program_code.strip():
            raise ValueError("DesiredProgram program_code must not be empty")
        if not self.program_name.strip():
            raise ValueError("DesiredProgram program_name must not be empty")
