from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class DocumentMetadataDTO:
    id: str
    tenant_id: str
    document_type: str
    storage_key: str
    sha256: str
    mime: str
    size: int
    immutable: bool
    created_at: datetime | None = None


@dataclass(frozen=True)
class DataSourceDefinitionDTO:
    id: str
    tenant_id: str
    source_code: str
    result_schema: str
    parameters: str
    required_capability: str
    retrieval_ref: str
    is_active: bool


@dataclass(frozen=True)
class GenerationRequestDTO:
    id: str
    tenant_id: str
    idempotency_key: str
    operation_type: str
    status: str
    result_ref: str | None
    request_ref: str | None
    duplicate: bool = False
