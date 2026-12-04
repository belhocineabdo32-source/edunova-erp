from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.group import GroupStatus


class GroupBase(BaseModel):
    code: str = Field(max_length=20)
    name: str = Field(max_length=100)
    branch: str | None = Field(default=None, max_length=100)
    min_capacity: int = Field(default=1, ge=1)
    max_capacity: int = Field(default=30, ge=1)
    status: GroupStatus = GroupStatus.PLANNING
    is_active: bool = True

    @model_validator(mode="after")
    def validate_capacity(self):
        if self.min_capacity > self.max_capacity:
            raise ValueError("min_capacity cannot exceed max_capacity.")
        return self


class GroupCreate(GroupBase):
    subject_id: str
    # D2 optional academic depth.
    program_id: str | None = None
    level_id: str | None = None


class GroupUpdate(BaseModel):
    code: str | None = Field(default=None, max_length=20)
    name: str | None = Field(default=None, max_length=100)
    branch: str | None = Field(default=None, max_length=100)
    min_capacity: int | None = Field(default=None, ge=1)
    max_capacity: int | None = Field(default=None, ge=1)
    status: GroupStatus | None = None
    is_active: bool | None = None
    subject_id: str | None = None
    program_id: str | None = None
    level_id: str | None = None


class GroupResponse(GroupBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str
    subject_id: str
    program_id: str | None = None
    level_id: str | None = None
    created_at: datetime
    updated_at: datetime
