from pydantic import BaseModel, ConfigDict, Field


class ClassBase(BaseModel):
    code: str = Field(max_length=20)
    name: str = Field(max_length=100)
    description: str | None = None
    capacity: int = Field(default=30, ge=1)
    display_order: int = Field(default=1, ge=1)
    is_active: bool = True


class ClassCreate(ClassBase):
    program_id: str
    academic_year_id: str


class ClassUpdate(BaseModel):
    code: str | None = Field(default=None, max_length=20)
    name: str | None = Field(default=None, max_length=100)
    description: str | None = None
    capacity: int | None = Field(default=None, ge=1)
    display_order: int | None = Field(default=None, ge=1)
    is_active: bool | None = None
    program_id: str | None = None
    academic_year_id: str | None = None


class ClassResponse(ClassBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str
    program_id: str
    academic_year_id: str
