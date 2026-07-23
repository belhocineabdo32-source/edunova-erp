from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enrollment import EnrollmentStatus


class EnrollmentCreate(BaseModel):
    student_id: str
    subject_id: str
    program_id: str
    level_id: str
    group_id: str | None = None
    status: EnrollmentStatus = EnrollmentStatus.DRAFT


class GroupAssignmentCreate(BaseModel):
    group_id: str


class EnrollmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str
    student_id: str
    subject_id: str
    program_id: str
    level_id: str
    current_group_id: str | None
    status: EnrollmentStatus
    created_at: datetime
    updated_at: datetime


class EnrollmentGroupAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    enrollment_id: str
    group_id: str
    assigned_at: datetime
    ended_at: datetime | None
