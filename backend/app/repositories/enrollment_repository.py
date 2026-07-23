from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.enrollment import Enrollment, EnrollmentStatus
from app.models.enrollment_group_assignment import EnrollmentGroupAssignment
from app.repositories.base_repository import BaseRepository


class EnrollmentRepository(BaseRepository[Enrollment]):
    model = Enrollment

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def get_by_id(self, enrollment_id: str) -> Enrollment | None:
        return self.get(enrollment_id)

    def list_by_school(self, school_id: str) -> list[Enrollment]:
        return (
            self.query.filter(Enrollment.school_id == school_id)
            .order_by(Enrollment.created_at.desc())
            .all()
        )

    def has_open_for_student_subject(self, student_id: str, subject_id: str) -> bool:
        terminal_statuses = (
            EnrollmentStatus.COMPLETED,
            EnrollmentStatus.CANCELLED,
            EnrollmentStatus.TRANSFERRED,
            EnrollmentStatus.GRADUATED,
        )
        return (
            self.query.filter(
                Enrollment.student_id == student_id,
                Enrollment.subject_id == subject_id,
                Enrollment.status.notin_(terminal_statuses),
            ).first()
            is not None
        )

    def get_active_assignment(
        self, enrollment_id: str
    ) -> EnrollmentGroupAssignment | None:
        return (
            self.db.query(EnrollmentGroupAssignment)
            .filter(
                EnrollmentGroupAssignment.enrollment_id == enrollment_id,
                EnrollmentGroupAssignment.ended_at.is_(None),
            )
            .first()
        )
