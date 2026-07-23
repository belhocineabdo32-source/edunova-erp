from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr


class TeacherCreate(BaseModel):
    # User
    first_name: str
    last_name: str
    email: EmailStr
    phone: str | None = None
    password: str

    # Teacher
    employee_code: str
    specialization: str | None = None
    qualification: str | None = None
    hire_date: date | None = None
    salary: Decimal | None = None


class TeacherUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None

    specialization: str | None = None
    qualification: str | None = None
    hire_date: date | None = None
    salary: Decimal | None = None

    is_active: bool | None = None


class TeacherResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str

    employee_code: str

    first_name: str
    last_name: str
    email: EmailStr
    phone: str | None

    specialization: str | None
    qualification: str | None
    hire_date: date | None
    salary: Decimal | None

    is_active: bool

    created_at: datetime


class TeacherListResponse(BaseModel):
    items: list[TeacherResponse]

    page: int
    page_size: int

    total: int
    pages: int
