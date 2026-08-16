from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class TemplateCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=100)
    is_active: bool = True


class TemplateUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=100)
    is_active: bool | None = None


class TemplateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id (ADR-027 zero translation)
    code: str
    name: str
    is_active: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None


class VersionContent(BaseModel):
    """Schema-driven TemplateDefinition content (TQ1). The body is the
    sandboxed Jinja template; bindings map names to paths INSIDE the
    declared allowed schema; assets are controlled references (TQ15)."""

    body_html: str
    allowed_schema: dict[str, Any] = Field(default_factory=dict)
    bindings: dict[str, str] = Field(default_factory=dict)
    output_capabilities: list[str] = Field(default_factory=lambda: ["html", "print"])
    asset_refs: list[str] = Field(default_factory=list)
    localization_variants: dict[str, Any] = Field(default_factory=dict)


class VersionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body_html: str | None = None
    allowed_schema: dict[str, Any] | None = None
    bindings: dict[str, str] | None = None
    output_capabilities: list[str] | None = None
    asset_refs: list[str] | None = None
    localization_variants: dict[str, Any] | None = None


class PublishRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    effective_from: datetime | None = None


class PreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    locale: str | None = None
    payload: dict[str, Any] | None = None


class VersionResponse(BaseModel):
    id: str
    school_id: str
    template_id: str
    number: int
    status: str
    effective_from: datetime | None = None
    definition_id: str | None = None
    definition: dict[str, Any] | None = None
