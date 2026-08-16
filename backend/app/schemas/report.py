from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ReportDefinitionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=100)
    data_source_code: str = Field(min_length=1, max_length=100)
    template_id: str = Field(min_length=1, max_length=36)
    template_version: int = Field(ge=1)
    default_parameters: dict[str, Any] | None = None
    excel_schema: Any | None = None
    is_active: bool = True


class ReportDefinitionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=100)
    is_active: bool | None = None
    data_source_code: str | None = Field(default=None, min_length=1, max_length=100)
    template_id: str | None = Field(default=None, min_length=1, max_length=36)
    template_version: int | None = Field(default=None, ge=1)
    default_parameters: dict[str, Any] | None = None
    excel_schema: Any | None = None


class ReportDefinitionResponse(BaseModel):
    id: str
    category: str
    school_id: str
    code: str
    name: str
    data_source_code: str
    template_id: str
    template_version: int
    default_parameters: dict[str, Any]
    excel_schema: Any | None = None
    is_active: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ReportRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    parameters: dict[str, Any] | None = None
    locale: str | None = None
