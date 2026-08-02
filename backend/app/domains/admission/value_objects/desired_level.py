from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class DesiredLevel(ValueObject):
    level_code: str
    level_name: str

    def __post_init__(self) -> None:
        if not self.level_code.strip():
            raise ValueError("DesiredLevel level_code must not be empty")
        if not self.level_name.strip():
            raise ValueError("DesiredLevel level_name must not be empty")
