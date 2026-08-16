from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LevelBase(BaseModel):
    code: str = Field(max_length=20)
    name: str = Field(max_length=100)
    description: str | None = Field(default=None, max_length=255)
    display_order: int = Field(default=1, ge=1)
    is_active: bool = True


class LevelCreate(LevelBase):
    # ADR-044 Phase 1 (Q2): Curriculum is the authoritative parent.
    curriculum_id: str


class LevelUpdate(BaseModel):
    code: str | None = Field(default=None, max_length=20)
    name: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    display_order: int | None = Field(default=None, ge=1)
    is_active: bool | None = None
    curriculum_id: str | None = None


class LevelResponse(LevelBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str
    curriculum_id: str
    created_at: datetime
    updated_at: datetime
