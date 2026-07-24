from __future__ import annotations

import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class TransitionId:
    value: uuid.UUID

    def __str__(self) -> str:
        return str(self.value)

    @classmethod
    def generate(cls) -> TransitionId:
        return cls(value=uuid.uuid4())

    @classmethod
    def from_string(cls, raw: str) -> TransitionId:
        return cls(value=uuid.UUID(raw))
