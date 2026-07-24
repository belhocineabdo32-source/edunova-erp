from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ActionType:
    name: str
    parameters: dict | None = None

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("Action name must not be empty")
