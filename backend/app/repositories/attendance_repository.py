from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.attendance import Attendance
from app.models.learning_session import LearningSession
from app.repositories.base_repository import BaseRepository


class LearningSessionRepository(BaseRepository[LearningSession]):
    model = LearningSession

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def list_by_school(self, school_id: str) -> list[LearningSession]:
        return (
            self.query.filter(LearningSession.school_id == school_id)
            .order_by(LearningSession.starts_at.desc())
            .all()
        )


class AttendanceRepository(BaseRepository[Attendance]):
    model = Attendance

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def get_by_enrollment_session(
        self, enrollment_id: str, session_id: str
    ) -> Attendance | None:
        return self.query.filter(
            Attendance.enrollment_id == enrollment_id,
            Attendance.session_id == session_id,
        ).first()

    def list_by_enrollment(self, enrollment_id: str) -> list[Attendance]:
        return (
            self.query.filter(Attendance.enrollment_id == enrollment_id)
            .order_by(Attendance.recorded_at.desc())
            .all()
        )
