from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class TemplateDTO:
    id: str
    tenant_id: str
    code: str
    name: str
    is_active: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True)
class TemplateVersionDTO:
    id: str
    tenant_id: str
    template_id: str
    number: int
    status: str
    effective_from: datetime | None
    definition_id: str | None
    definition: TemplateDefinitionDTO | None = None


@dataclass(frozen=True)
class TemplateDefinitionDTO:
    id: str
    version_id: str
    body_html: str
    allowed_schema: dict[str, Any] = field(default_factory=dict)
    bindings: dict[str, str] = field(default_factory=dict)
    output_capabilities: list[str] = field(default_factory=list)
    asset_refs: list[str] = field(default_factory=list)
    localization_variants: dict[str, Any] = field(default_factory=dict)
