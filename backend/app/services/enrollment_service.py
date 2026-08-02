from __future__ import annotations

from datetime import UTC, datetime
from typing import ClassVar

from sqlalchemy.orm import Session

from app.exceptions.enrollments import (
    ActiveEnrollmentExistsException,
    EnrollmentGroupMismatchException,
    EnrollmentGroupRequiredException,
    EnrollmentInvalidStateException,
    EnrollmentNotFoundException,
)
from app.exceptions.groups import GroupNotFoundException
from app.exceptions.levels import LevelNotFoundException
from app.exceptions.programs import ProgramNotFoundException
from app.exceptions.students import StudentNotFoundException
from app.exceptions.subjects import SubjectNotFoundException
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.models.enrollment_group_assignment import EnrollmentGroupAssignment
from app.models.group import GroupStatus
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.group_repository import GroupRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.subject_repository import SubjectRepository
from app.schemas.enrollment import EnrollmentCreate
from app.services.base_service import BaseService


class EnrollmentService(BaseService):
    _GROUP_OPTIONAL_STATUSES: ClassVar[frozenset[EnrollmentStatus]] = frozenset(
        {
            EnrollmentStatus.DRAFT,
            EnrollmentStatus.WAITING_PLACEMENT,
        }
    )

    def __init__(self, db: Session) -> None:
        super().__init__(db)
        self.repo = EnrollmentRepository(db)
        self.students = StudentRepository(db)
        self.subjects = SubjectRepository(db)
        self.programs = ProgramRepository(db)
        self.levels = LevelRepository(db)
        self.groups = GroupRepository(db)

    def _get_enrollment(self, enrollment_id: str, school_id: str) -> Enrollment:
        enrollment = self.repo.get_by_id(enrollment_id)
        if enrollment is None or enrollment.school_id != school_id:
            raise EnrollmentNotFoundException()
        return enrollment

    def _validate_relationships(self, school_id: str, data: EnrollmentCreate) -> None:
        student = self.students.get_by_id(data.student_id)
        if student is None or student.school_id != school_id:
            raise StudentNotFoundException()
        subject = self.subjects.get_by_id(data.subject_id)
        if subject is None or subject.school_id != school_id:
            raise SubjectNotFoundException()
        program = self.programs.get_by_id(data.program_id)
        if program is None or program.school_id != school_id:
            raise ProgramNotFoundException()
        level = self.levels.get_by_id(data.level_id)
        if level is None or level.school_id != school_id:
            raise LevelNotFoundException()
        if level.program_id != data.program_id:
            raise EnrollmentGroupMismatchException()

    def _validate_group(
        self, school_id: str, enrollment: Enrollment, group_id: str
    ) -> None:
        group = self.groups.get_by_id(group_id)
        if group is None or group.school_id != school_id:
            raise GroupNotFoundException()
        if (
            group.subject_id != enrollment.subject_id
            or group.program_id != enrollment.program_id
            or group.level_id != enrollment.level_id
        ):
            raise EnrollmentGroupMismatchException()
        if group.status not in {GroupStatus.OPEN, GroupStatus.ACTIVE}:
            raise EnrollmentInvalidStateException(
                "The group is not open for enrollment."
            )

    def _assign_group(self, enrollment: Enrollment, group_id: str) -> None:
        active_assignment = self.repo.get_active_assignment(enrollment.id)
        if active_assignment is not None:
            active_assignment.ended_at = datetime.now(UTC)
        self.db.add(
            EnrollmentGroupAssignment(enrollment_id=enrollment.id, group_id=group_id)
        )
        enrollment.current_group_id = group_id

    def list_enrollments(self, school_id: str) -> list[Enrollment]:
        return self.repo.list_by_school(school_id)

    def get_enrollment(self, enrollment_id: str, school_id: str) -> Enrollment:
        return self._get_enrollment(enrollment_id, school_id)

    def create_enrollment(self, school_id: str, data: EnrollmentCreate) -> Enrollment:
        self._validate_relationships(school_id, data)
        if self.repo.has_open_for_student_subject(data.student_id, data.subject_id):
            raise ActiveEnrollmentExistsException()
        if data.group_id is None and data.status not in self._GROUP_OPTIONAL_STATUSES:
            raise EnrollmentGroupRequiredException()

        enrollment = Enrollment(
            school_id=school_id,
            student_id=data.student_id,
            subject_id=data.subject_id,
            program_id=data.program_id,
            level_id=data.level_id,
            status=data.status,
        )
        if data.group_id is not None:
            self._validate_group(school_id, enrollment, data.group_id)

        with self.uow:
            self.repo.add(enrollment)
            if data.group_id is not None:
                self._assign_group(enrollment, data.group_id)
                self.repo.update(enrollment)
            self.uow.commit()
        return enrollment

    def assign_group(
        self, enrollment_id: str, school_id: str, group_id: str
    ) -> Enrollment:
        enrollment = self._get_enrollment(enrollment_id, school_id)
        if enrollment.current_group_id is not None:
            raise EnrollmentInvalidStateException(
                "Use transfer_group for an enrollment that already has a group."
            )
        self._validate_group(school_id, enrollment, group_id)
        with self.uow:
            self._assign_group(enrollment, group_id)
            self.repo.update(enrollment)
            self.uow.commit()
        return enrollment

    def transfer_group(
        self, enrollment_id: str, school_id: str, group_id: str
    ) -> Enrollment:
        enrollment = self._get_enrollment(enrollment_id, school_id)
        if enrollment.current_group_id is None:
            raise EnrollmentInvalidStateException(
                "Assign a group before transferring the enrollment."
            )
        if enrollment.current_group_id == group_id:
            raise EnrollmentInvalidStateException(
                "The enrollment is already assigned to this group."
            )
        self._validate_group(school_id, enrollment, group_id)
        with self.uow:
            self._assign_group(enrollment, group_id)
            self.repo.update(enrollment)
            self.uow.commit()
        return enrollment

    def activate(self, enrollment_id: str, school_id: str) -> Enrollment:
        enrollment = self._get_enrollment(enrollment_id, school_id)
        if enrollment.current_group_id is None:
            raise EnrollmentGroupRequiredException()
        if enrollment.status not in {
            EnrollmentStatus.DRAFT,
            EnrollmentStatus.WAITING_PAYMENT,
        }:
            raise EnrollmentInvalidStateException(
                "Only draft or waiting-payment enrollments can be activated."
            )
        with self.uow:
            enrollment.status = EnrollmentStatus.ACTIVE
            self.repo.update(enrollment)
            self.uow.commit()
        return enrollment

    def pause(self, enrollment_id: str, school_id: str) -> Enrollment:
        enrollment = self._get_enrollment(enrollment_id, school_id)
        if enrollment.status != EnrollmentStatus.ACTIVE:
            raise EnrollmentInvalidStateException(
                "Only active enrollments can be paused."
            )
        with self.uow:
            enrollment.status = EnrollmentStatus.PAUSED
            self.repo.update(enrollment)
            self.uow.commit()
        return enrollment

    def resume(self, enrollment_id: str, school_id: str) -> Enrollment:
        enrollment = self._get_enrollment(enrollment_id, school_id)
        if enrollment.status != EnrollmentStatus.PAUSED:
            raise EnrollmentInvalidStateException(
                "Only paused enrollments can be resumed."
            )
        with self.uow:
            enrollment.status = EnrollmentStatus.ACTIVE
            self.repo.update(enrollment)
            self.uow.commit()
        return enrollment

    def complete(self, enrollment_id: str, school_id: str) -> Enrollment:
        enrollment = self._get_enrollment(enrollment_id, school_id)
        if enrollment.status not in {EnrollmentStatus.ACTIVE, EnrollmentStatus.PAUSED}:
            raise EnrollmentInvalidStateException(
                "Only active or paused enrollments can be completed."
            )
        with self.uow:
            enrollment.status = EnrollmentStatus.COMPLETED
            self.repo.update(enrollment)
            self.uow.commit()
        return enrollment

    def cancel(self, enrollment_id: str, school_id: str) -> Enrollment:
        enrollment = self._get_enrollment(enrollment_id, school_id)
        if enrollment.status in {
            EnrollmentStatus.COMPLETED,
            EnrollmentStatus.CANCELLED,
            EnrollmentStatus.GRADUATED,
        }:
            raise EnrollmentInvalidStateException(
                "This enrollment cannot be cancelled."
            )
        with self.uow:
            enrollment.status = EnrollmentStatus.CANCELLED
            self.repo.update(enrollment)
            self.uow.commit()
        return enrollment
