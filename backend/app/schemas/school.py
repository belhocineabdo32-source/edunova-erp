from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr


class SchoolBase(BaseModel):
    name: str
    code: str
    email: EmailStr | None = None
    phone: str | None = None
    address: str | None = None
    logo: str | None = None
    language: str = "fr"
    timezone: str = "Africa/Algiers"
    currency: str = "DZD"


class SchoolCreate(SchoolBase):
    pass


class SchoolUpdate(BaseModel):
    name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    address: str | None = None
    logo: str | None = None
    language: str | None = None
    timezone: str | None = None
    currency: str | None = None
    is_active: bool | None = None


class SchoolResponse(SchoolBase):
    id: str
    subscription_plan: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
