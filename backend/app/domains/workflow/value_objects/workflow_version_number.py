from __future__ import annotations

from dataclasses import dataclass


from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class WorkflowVersionNumber:
    value: int

    def __post_init__(self) -> None:
        if self.value < 1:
            raise ValueError("Version number must be a positive integer")

    def __str__(self) -> str:
        return str(self.value)

    def next(self) -> WorkflowVersionNumber:
        return WorkflowVersionNumber(value=self.value + 1)
