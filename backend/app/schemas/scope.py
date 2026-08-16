from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ScopeBase(BaseModel):
    code: str = Field(max_length=20)
    name: str = Field(max_length=100)
    description: str | None = Field(default=None, max_length=255)
    display_order: int = Field(default=1, ge=1)
    is_active: bool = True


class ScopeCreate(ScopeBase):
    level_id: str


class ScopeUpdate(BaseModel):
    code: str | None = Field(default=None, max_length=20)
    name: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    display_order: int | None = Field(default=None, ge=1)
    is_active: bool | None = None
    level_id: str | None = None


class ScopeResponse(ScopeBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str
    level_id: str
    created_at: datetime
    updated_at: datetime
