from datetime import date

from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.models.academic_year import AcademicYear
from app.repositories.base_repository import BaseRepository


class AcademicYearRepository(BaseRepository[AcademicYear]):
    model = AcademicYear

    def __init__(self, db: Session):
        super().__init__(db)

    def get_current(
        self,
        school_id: str,
    ) -> AcademicYear | None:

        return (
            self.db.query(AcademicYear)
            .filter(
                AcademicYear.school_id == school_id,
                AcademicYear.is_current.is_(True),
            )
            .first()
        )

    def find_overlapping(
        self,
        school_id: str,
        start_date: date,
        end_date: date,
    ) -> AcademicYear | None:

        return (
            self.db.query(AcademicYear)
            .filter(
                AcademicYear.school_id == school_id,
                and_(
                    AcademicYear.start_date <= end_date,
                    AcademicYear.end_date >= start_date,
                ),
            )
            .first()
        )
