from math import ceil

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.student import Student
from app.repositories.student_repository import StudentRepository
from app.schemas.student import (
    StudentCreate,
    StudentUpdate,
)
from app.services.base_service import BaseService


class StudentService(BaseService):
    def __init__(self, db: Session) -> None:
        super().__init__(db)
        self.repo = StudentRepository(db)

    def create(
        self,
        school_id: str,
        data: StudentCreate,
    ):

        existing = self.repo.get_by_student_code(
            school_id,
            data.student_code,
        )

        if existing:
            raise ValueError("Student code already exists.")

        student = Student(
            school_id=school_id,
            **data.model_dump(),
        )

        with self.uow:
            student = self.repo.add(student)
            self.uow.commit()

        return student

    def get_student(
        self,
        student_id: str,
        school_id: str,
    ) -> Student | None:
        return self.repo.get_by_id_and_school(student_id, school_id)

    def get_or_404(
        self,
        student_id: str,
        school_id: str,
    ):
        student = self.get_student(student_id, school_id)

        if not student:
            raise HTTPException(
                status_code=404,
                detail="Student not found",
            )

        return student

    def list(
        self,
        school_id: str,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
    ):

        students, total = self.repo.paginate(
            school_id,
            page,
            page_size,
            search,
        )

        return {
            "items": students,
            "page": page,
            "page_size": page_size,
            "total": total,
            "pages": ceil(total / page_size) if total else 0,
        }

    def update(
        self,
        student: Student,
        data: StudentUpdate,
    ):

        values = data.model_dump(exclude_unset=True)

        for key, value in values.items():
            setattr(student, key, value)

        with self.uow:
            self.repo.update(student)
            self.uow.commit()

        return student

    def delete(
        self,
        student: Student,
    ):
        with self.uow:
            self.repo.delete(student)
            self.uow.commit()
