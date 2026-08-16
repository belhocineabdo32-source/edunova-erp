from __future__ import annotations

import re
from dataclasses import dataclass

_HEX = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class Sha256Hex:
    """ADR-045 T0/TQ8 — SHA-256 content hash (64 lowercase hex chars)."""

    value: str

    def __post_init__(self) -> None:
        if not _HEX.match(self.value):
            raise ValueError("SHA-256 must be 64 lowercase hex characters")


@dataclass(frozen=True)
class IdempotencyKey:
    """ADR-045 T0 — idempotency key for document generation operations
    (non-empty, ≤200 chars)."""

    value: str

    def __post_init__(self) -> None:
        if not self.value:
            raise ValueError("Idempotency key must not be empty")
        if len(self.value) > 200:
            raise ValueError("Idempotency key must be at most 200 characters")
