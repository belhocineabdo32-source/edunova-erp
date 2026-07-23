from sqlalchemy.orm import Session

from app.models.academic_year import (
    AcademicYear,
    AcademicYearStatus,
)

from app.repositories.academic_year_repository import (
    AcademicYearRepository,
)

from app.schemas.academic_year import (
    AcademicYearCreate,
    AcademicYearUpdate,
)
from app.services.base_service import BaseService

from app.exceptions.academic import (
    AcademicYearDateError,
    AcademicYearNotFoundError,
    AcademicYearOverlapError,
)


class AcademicYearService(BaseService):
    def __init__(self, db: Session):
        super().__init__(db)
        self.repo = AcademicYearRepository(db)

    # ---------------------------------
    # List
    # ---------------------------------

    def list(
        self,
        school_id: str,
    ) -> list[AcademicYear]:

        return self.repo.find_by(
            school_id=school_id,
        )

    # ---------------------------------
    # Get
    # ---------------------------------

    def get(
        self,
        academic_year_id: str,
        school_id: str,
    ) -> AcademicYear:

        academic_year = self.repo.find_one_by(
            id=academic_year_id,
            school_id=school_id,
        )

        if academic_year is None:
            raise AcademicYearNotFoundError()

        return academic_year

    # ---------------------------------
    # Create
    # ---------------------------------

    def create(
        self,
        school_id: str,
        data: AcademicYearCreate,
    ) -> AcademicYear:

        # Validate dates
        if data.start_date >= data.end_date:
            raise AcademicYearDateError()

        # Check overlapping years
        overlap = self.repo.find_overlapping(
            school_id=school_id,
            start_date=data.start_date,
            end_date=data.end_date,
        )

        if overlap:
            raise AcademicYearOverlapError()

        # Handle current academic year
        with self.uow:
            if data.is_current:
                current = self.repo.get_current(
                    school_id,
                )

                if current:
                    current.is_current = False
                    current.status = AcademicYearStatus.CLOSED

                    self.repo.update(current)

                status = AcademicYearStatus.ACTIVE

            else:
                status = AcademicYearStatus.PLANNED

            academic_year = AcademicYear(
                school_id=school_id,
                name=data.name,
                start_date=data.start_date,
                end_date=data.end_date,
                status=status,
                is_current=data.is_current,
            )
            academic_year = self.repo.add(academic_year)
            self.uow.commit()

        return academic_year

    # ---------------------------------
    # Update
    # ---------------------------------

    def update(
        self,
        academic_year_id: str,
        school_id: str,
        data: AcademicYearUpdate,
    ) -> AcademicYear:

        academic_year = self.repo.find_one_by(
            id=academic_year_id,
            school_id=school_id,
        )

        if academic_year is None:
            raise AcademicYearNotFoundError()

        values = data.model_dump(
            exclude_unset=True,
        )

        start_date = values.get(
            "start_date",
            academic_year.start_date,
        )

        end_date = values.get(
            "end_date",
            academic_year.end_date,
        )

        if start_date >= end_date:
            raise AcademicYearDateError()

        overlap = self.repo.find_overlapping(
            school_id=school_id,
            start_date=start_date,
            end_date=end_date,
        )

        if overlap and overlap.id != academic_year.id:
            raise AcademicYearOverlapError()

        with self.uow:
            # Switching current academic year
            if values.get("is_current"):
                current = self.repo.get_current(
                    school_id,
                )

                if current and current.id != academic_year.id:
                    current.is_current = False
                    current.status = AcademicYearStatus.CLOSED

                    self.repo.update(current)

                values["status"] = AcademicYearStatus.ACTIVE

            for key, value in values.items():
                setattr(academic_year, key, value)

            academic_year = self.repo.update(academic_year)
            self.uow.commit()

        return academic_year

    # ---------------------------------
    # Delete
    # ---------------------------------

    def delete(
        self,
        academic_year_id: str,
        school_id: str,
    ) -> None:

        academic_year = self.repo.find_one_by(
            id=academic_year_id,
            school_id=school_id,
        )

        if academic_year is None:
            raise AcademicYearNotFoundError()

        with self.uow:
            self.repo.delete(
                academic_year,
            )
            self.uow.commit()
