from __future__ import annotations

import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class StepId:
    value: uuid.UUID

    def __str__(self) -> str:
        return str(self.value)

    @classmethod
    def generate(cls) -> StepId:
        return cls(value=uuid.uuid4())

    @classmethod
    def from_string(cls, raw: str) -> StepId:
        return cls(value=uuid.UUID(raw))
