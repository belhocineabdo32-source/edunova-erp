from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict


class AcademicYearStatus(str, Enum):
    planned = "planned"
    active = "active"
    closed = "closed"
    archived = "archived"


class AcademicYearBase(BaseModel):
    name: str
    start_date: date
    end_date: date


class AcademicYearCreate(AcademicYearBase):
    is_current: bool = False


class AcademicYearUpdate(BaseModel):
    name: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    status: AcademicYearStatus | None = None
    is_current: bool | None = None


class AcademicYearResponse(AcademicYearBase):
    model_config = ConfigDict(from_attributes=True)

    id: str

    school_id: str

    status: AcademicYearStatus

    is_current: bool

    created_at: datetime

    updated_at: datetime


class AcademicYearListResponse(BaseModel):
    items: list[AcademicYearResponse]

    page: int
    page_size: int

    total: int
    pages: int
