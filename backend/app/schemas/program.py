from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProgramBase(BaseModel):
    code: str

    name: str

    description: str | None = None

    display_order: int = 1

    is_active: bool = True


class ProgramCreate(ProgramBase):
    pass


class ProgramUpdate(BaseModel):
    code: str | None = None

    name: str | None = None

    description: str | None = None

    display_order: int | None = None

    is_active: bool | None = None


class ProgramResponse(ProgramBase):
    model_config = ConfigDict(from_attributes=True)

    id: str

    school_id: str

    created_at: datetime

    updated_at: datetime
