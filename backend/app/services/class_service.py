from sqlalchemy.orm import Session

from app.models.class_model import Class

from app.repositories.class_repository import ClassRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.academic_year_repository import AcademicYearRepository

from app.schemas.class_schema import (
    ClassCreate,
    ClassUpdate,
)

from app.exceptions.classes import (
    ClassNotFoundException,
    ClassAlreadyExistsException,
)

from app.exceptions.programs import (
    ProgramNotFoundException,
)

from app.exceptions.academic_years import (
    AcademicYearNotFoundException,
)


class ClassService:
    def __init__(
        self,
        db: Session,
    ):
        self.repo = ClassRepository(db)
        self.programs = ProgramRepository(db)
        self.academic_years = AcademicYearRepository(db)

    # -------------------------
    # List
    # -------------------------

    def list_classes(
        self,
        school_id: str,
    ) -> list[Class]:

        return self.repo.find_by(
            school_id=school_id,
        )

    # -------------------------
    # Get
    # -------------------------

    def get_class(
        self,
        class_id: str,
        school_id: str,
    ) -> Class:

        obj = self.repo.find_one_by(
            id=class_id,
            school_id=school_id,
        )

        if obj is None:
            raise ClassNotFoundException()

        return obj

    # -------------------------
    # Create
    # -------------------------

    def create_class(
        self,
        school_id: str,
        data: ClassCreate,
    ) -> Class:
        print("=" * 60)
        print("CURRENT SCHOOL:", school_id)
        print("PROGRAM ID:", data.program_id)

        program = self.programs.find_one_by(
            id=data.program_id,
            school_id=school_id,
        )
        print("PROGRAM:", program)
        print("=" * 60)

        existing = self.repo.find_one_by(
            school_id=school_id,
            code=data.code,
        )

        if existing:
            raise ClassAlreadyExistsException()

        program = self.programs.find_one_by(
            id=data.program_id,
            school_id=school_id,
        )

        if program is None:
            raise ValueError("Program not found.")

        academic_year = self.academic_years.find_one_by(
            id=data.academic_year_id,
            school_id=school_id,
        )

        if academic_year is None:
            raise ValueError("Academic year not found.")

        obj = Class(
            school_id=school_id,
            **data.model_dump(),
        )

        return self.repo.add(obj)

    # -------------------------
    # Update
    # -------------------------

    def update_class(
        self,
        class_id: str,
        school_id: str,
        data: ClassUpdate,
    ) -> Class:

        obj = self.repo.find_one_by(
            id=class_id,
            school_id=school_id,
        )

        if obj is None:
            raise ClassNotFoundException()

        values = data.model_dump(
            exclude_unset=True,
        )

        if "code" in values:
            existing = self.repo.find_one_by(
                school_id=school_id,
                code=values["code"],
            )

            if existing and existing.id != obj.id:
                raise ClassAlreadyExistsException()

        if "program_id" in values:
            program = self.programs.find_one_by(
                id=values["program_id"],
                school_id=school_id,
            )

            if program is None:
                raise ProgramNotFoundException()

        if "academic_year_id" in values:
            academic_year = self.academic_years.find_one_by(
                id=values["academic_year_id"],
                school_id=school_id,
            )

            if academic_year is None:
                raise AcademicYearNotFoundException()

        for key, value in values.items():
            setattr(obj, key, value)

        return self.repo.update(obj)

    # -------------------------
    # Delete
    # -------------------------

    def delete_class(
        self,
        class_id: str,
        school_id: str,
    ) -> None:

        obj = self.repo.find_one_by(
            id=class_id,
            school_id=school_id,
        )

        if obj is None:
            raise ClassNotFoundException()

        self.repo.delete(obj)
