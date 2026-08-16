from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReceiptConfigRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    template_id: str = Field(min_length=1, max_length=36)
    template_version: int = Field(ge=1)
    locale: str | None = None
    numbering_enabled: bool = False
    numbering_prefix: str = "REC-"


class ReceiptConfigResponse(BaseModel):
    id: str
    school_id: str
    template_id: str
    template_version: int
    locale: str | None
    numbering_enabled: bool
    numbering_prefix: str
    next_sequence: int


class GenerateReceiptRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    payment_id: str = Field(min_length=1, max_length=36)
    idempotency_key: str = Field(min_length=1, max_length=200)


class ReceiptResponse(BaseModel):
    id: str
    school_id: str
    document_type: str
    source_ref: str | None
    snapshot_id: str | None
    sha256: str
    mime: str
    size: int
    lifecycle: str
    generated_at: datetime | None = None
    generated_by: str | None = None
    finalized_at: datetime | None = None
    finalized_by: str | None = None
    created_at: datetime | None = None
