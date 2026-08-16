from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from app.domains.document_engine.identifiers import DocumentMetadataId
from app.domains.document_engine.value_objects import Sha256Hex, StorageKey
from app.domains.shared.aggregate_root import AggregateRoot

# ADR-045 T0 — generic document metadata foundation. No business fields
# belonging to future domains (no certificate/receipt/report/attestation
# fields). The storage key is NOT the authoritative identity — this record
# is. ``immutable`` marks final-artifact semantics (Q14 direction; T0 keeps
# it as metadata — the storage layer enforces no-overwrite).

_DOCUMENT_TYPE_PATTERN = frozenset(
    {"report", "operational_form", "official_document"}
)


@dataclass(kw_only=True)
class DocumentMetadata(AggregateRoot[DocumentMetadataId]):
    tenant_id: str
    document_type: str
    storage_key: StorageKey
    sha256: Sha256Hex
    mime: str
    size: int
    immutable: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    def __post_init__(self) -> None:
        if self.document_type not in _DOCUMENT_TYPE_PATTERN:
            raise ValueError(
                f"document_type must be one of {sorted(_DOCUMENT_TYPE_PATTERN)}"
            )
        if not self.mime or len(self.mime) > 100:
            raise ValueError("mime must be non-empty and ≤100 characters")
        if self.size < 0:
            raise ValueError("size must be non-negative")

    @staticmethod
    def create(
        *,
        tenant_id: str,
        document_type: str,
        storage_key: StorageKey,
        sha256: Sha256Hex,
        mime: str,
        size: int,
        immutable: bool = True,
        metadata_id: DocumentMetadataId | None = None,
    ) -> DocumentMetadata:
        return DocumentMetadata(
            id=metadata_id or DocumentMetadataId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            document_type=document_type,
            storage_key=storage_key,
            sha256=sha256,
            mime=mime,
            size=size,
            immutable=immutable,
        )
