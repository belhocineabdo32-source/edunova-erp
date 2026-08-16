from __future__ import annotations

import re
from dataclasses import dataclass

_TYPE_PATTERN = re.compile(r"^[a-z0-9_]+$")
_CODE_PATTERN = re.compile(r"^[a-z0-9_-]+$")
_YEAR_PATTERN = re.compile(r"^\d{4}$")


@dataclass(frozen=True)
class StorageKey:
    """ADR-045 T0/TQ8 — storage object key = tenant/year/document_type/
    document_id. The key is NOT the authoritative document identity
    (metadata is). Every segment is validated — no path separators,
    no ``..`` traversal, no absolute paths."""

    tenant_id: str
    year: int
    document_type: str
    document_id: str

    def __post_init__(self) -> None:
        if not _CODE_PATTERN.match(self.tenant_id):
            raise ValueError(
                "Storage key tenant segment must match [a-z0-9_-]+"
            )
        if not 1900 <= self.year <= 9999:
            raise ValueError("Storage key year must be a 4-digit year")
        if not _TYPE_PATTERN.match(self.document_type):
            raise ValueError(
                "Storage key document_type segment must match [a-z0-9_]+"
            )
        if (
            not self.document_id
            or len(self.document_id) > 100
            or not _CODE_PATTERN.match(self.document_id)
            or self.document_id in (".", "..")
        ):
            raise ValueError(
                "Storage key document_id segment must match [a-z0-9_-]+ "
                "(max 100 chars) and must not be a path traversal"
            )

    @property
    def value(self) -> str:
        return (
            f"{self.tenant_id}/{self.year}/"
            f"{self.document_type}/{self.document_id}"
        )

    @staticmethod
    def parse(value: str) -> StorageKey:
        parts = value.split("/")
        if len(parts) != 4:
            raise ValueError(
                f"Storage key must have 4 segments, got {len(parts)}"
            )
        return StorageKey(
            tenant_id=parts[0],
            year=int(parts[1]),
            document_type=parts[2],
            document_id=parts[3],
        )

    def __str__(self) -> str:
        return self.value
