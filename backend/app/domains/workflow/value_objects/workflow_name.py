from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared import ValueObject


@dataclass(frozen=True, kw_only=True)
class WorkflowName(ValueObject):
    value: str

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            raise ValueError("Workflow name must not be empty")
        if len(self.value) > 200:
            raise ValueError("Workflow name must not exceed 200 characters")

    def __str__(self) -> str:
        return self.value
