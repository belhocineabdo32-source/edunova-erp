from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.attendance import AttendanceStatus


class LearningSessionCreate(BaseModel):
    group_id: str
    starts_at: datetime
    duration_minutes: int = Field(gt=0)
    room: str | None = Field(default=None, max_length=100)
    lesson: str | None = Field(default=None, max_length=255)
    homework: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=1000)


class LearningSessionResponse(LearningSessionCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    school_id: str
    created_at: datetime
    updated_at: datetime


class AttendanceRecordCreate(BaseModel):
    enrollment_id: str
    session_id: str
    status: AttendanceStatus
    notes: str | None = Field(default=None, max_length=500)


class AttendanceResponse(AttendanceRecordCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    school_id: str
    recorded_at: datetime
