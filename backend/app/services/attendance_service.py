from __future__ import annotations

from sqlalchemy.orm import Session

from app.exceptions.attendance import (
    AttendanceAlreadyRecordedException,
    AttendanceEnrollmentMismatchException,
    AttendanceInvalidEnrollmentStateException,
    LearningSessionNotFoundException,
)
from app.exceptions.enrollments import EnrollmentNotFoundException
from app.exceptions.groups import GroupNotFoundException
from app.models.attendance import Attendance
from app.models.enrollment import EnrollmentStatus
from app.models.learning_session import LearningSession
from app.repositories.attendance_repository import (
    AttendanceRepository,
    LearningSessionRepository,
)
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.group_repository import GroupRepository
from app.schemas.attendance import AttendanceRecordCreate, LearningSessionCreate
from app.services.base_service import BaseService


class AttendanceService(BaseService):
    def __init__(self, db: Session) -> None:
        super().__init__(db)
        self.sessions = LearningSessionRepository(db)
        self.attendance = AttendanceRepository(db)
        self.enrollments = EnrollmentRepository(db)
        self.groups = GroupRepository(db)

    def create_session(
        self, school_id: str, data: LearningSessionCreate
    ) -> LearningSession:
        group = self.groups.get_by_id(data.group_id)
        if group is None or group.school_id != school_id:
            raise GroupNotFoundException()
        session = LearningSession(school_id=school_id, **data.model_dump())
        with self.uow:
            self.sessions.add(session)
            self.uow.commit()
        return session

    def list_sessions(self, school_id: str) -> list[LearningSession]:
        return self.sessions.list_by_school(school_id)

    def record_attendance(
        self, school_id: str, data: AttendanceRecordCreate
    ) -> Attendance:
        enrollment = self.enrollments.get_by_id(data.enrollment_id)
        if enrollment is None or enrollment.school_id != school_id:
            raise EnrollmentNotFoundException()
        session = self.sessions.get(data.session_id)
        if session is None or session.school_id != school_id:
            raise LearningSessionNotFoundException()
        if enrollment.status != EnrollmentStatus.ACTIVE:
            raise AttendanceInvalidEnrollmentStateException()
        if enrollment.current_group_id != session.group_id:
            raise AttendanceEnrollmentMismatchException()
        if (
            self.attendance.get_by_enrollment_session(enrollment.id, session.id)
            is not None
        ):
            raise AttendanceAlreadyRecordedException()

        attendance = Attendance(school_id=school_id, **data.model_dump())
        with self.uow:
            self.attendance.add(attendance)
            self.uow.commit()
        return attendance

    def list_enrollment_attendance(
        self, enrollment_id: str, school_id: str
    ) -> list[Attendance]:
        enrollment = self.enrollments.get_by_id(enrollment_id)
        if enrollment is None or enrollment.school_id != school_id:
            raise EnrollmentNotFoundException()
        return self.attendance.list_by_enrollment(enrollment_id)
