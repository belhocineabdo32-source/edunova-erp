from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, EmailStr


class StudentStatus(str, Enum):
    active = "active"
    suspended = "suspended"
    graduated = "graduated"
    transferred = "transferred"


class Gender(str, Enum):
    male = "male"
    female = "female"


class StudentBase(BaseModel):
    first_name: str
    last_name: str

    gender: Gender

    birth_date: date | None = None

    email: EmailStr | None = None
    phone: str | None = None

    address: str | None = None

    guardian_name: str | None = None
    guardian_phone: str | None = None


class StudentCreate(StudentBase):
    student_code: str


class StudentUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None

    gender: Gender | None = None

    birth_date: date | None = None

    email: EmailStr | None = None
    phone: str | None = None

    address: str | None = None

    guardian_name: str | None = None
    guardian_phone: str | None = None

    status: StudentStatus | None = None


class StudentResponse(StudentBase):
    model_config = ConfigDict(from_attributes=True)

    id: str

    school_id: str

    student_code: str

    enrollment_date: date

    status: StudentStatus

    created_at: datetime

    updated_at: datetime
