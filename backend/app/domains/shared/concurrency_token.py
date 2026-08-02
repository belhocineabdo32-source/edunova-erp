from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.guard import Guard


@dataclass(frozen=True)
class ConcurrencyToken:
    version: int = 1

    def __post_init__(self) -> None:
        Guard.against(self.version < 1, "version", f"must be >= 1, got {self.version}")

    def increment(self) -> ConcurrencyToken:
        return ConcurrencyToken(version=self.version + 1)

    def is_compatible_with(self, other: ConcurrencyToken) -> bool:
        return self.version == other.version

    @staticmethod
    def initial() -> ConcurrencyToken:
        return ConcurrencyToken(version=1)
