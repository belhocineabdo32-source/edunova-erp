from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class GenerateDocumentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    template_id: str = Field(min_length=1, max_length=36)
    template_version: int = Field(ge=1)
    locale: str | None = None
    data_source_code: str | None = None
    parameters: dict[str, Any] | None = None
    source_ref: str | None = Field(default=None, max_length=200)
    idempotency_key: str = Field(min_length=1, max_length=200)
    retention_class: str = "official"
    retention_policy_ref: str | None = Field(default=None, max_length=100)
    replaces_document_id: str | None = Field(default=None, max_length=36)


class DocumentResponse(BaseModel):
    id: str
    school_id: str
    document_type: str
    source_ref: str | None
    snapshot_id: str | None
    artifact_storage_key: str
    sha256: str
    mime: str
    size: int
    lifecycle: str
    retention_class: str
    retention_policy_ref: str | None
    replaces_document_id: str | None
    generated_at: datetime | None = None
    generated_by: str | None = None
    finalized_at: datetime | None = None
    finalized_by: str | None = None
    created_at: datetime | None = None


class SnapshotResponse(BaseModel):
    id: str
    school_id: str
    document_id: str
    template_id: str
    template_version: int
    template_definition: str
    locale: str
    asset_versions: dict[str, str]
    parameters: dict[str, Any]
    source_context: dict[str, Any]
    rendering_metadata: dict[str, Any]
    generated_at: datetime | None = None
