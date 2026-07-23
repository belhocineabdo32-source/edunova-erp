from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SubjectBase(BaseModel):
    code: str

    name: str

    description: str | None = None

    color: str | None = None

    icon: str | None = None

    display_order: int = 1

    is_active: bool = True


class SubjectCreate(SubjectBase):
    pass


class SubjectUpdate(BaseModel):
    code: str | None = None

    name: str | None = None

    description: str | None = None

    color: str | None = None

    icon: str | None = None

    display_order: int | None = None

    is_active: bool | None = None


class SubjectResponse(SubjectBase):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: str

    school_id: str

    created_at: datetime

    updated_at: datetime
