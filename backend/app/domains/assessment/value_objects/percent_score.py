from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared import ValueObject


@dataclass(frozen=True, kw_only=True)
class PercentScore(ValueObject):
    value: float

    def __post_init__(self) -> None:
        if not 0 <= self.value <= 100:
            raise ValueError(
                f"PercentScore must be between 0 and 100, got {self.value}"
            )
