from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.student import Student
from app.repositories.base_repository import BaseRepository


class StudentRepository(BaseRepository[Student]):
    model = Student

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def get_by_id(self, student_id: str):
        return self.db.query(Student).filter(Student.id == student_id).first()

    def get_by_student_code(
        self,
        school_id: str,
        student_code: str,
    ):
        return (
            self.db.query(Student)
            .filter(
                Student.school_id == school_id,
                Student.student_code == student_code,
            )
            .first()
        )

    def paginate(
        self,
        school_id: str,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
    ):
        query = self.db.query(Student).filter(Student.school_id == school_id)

        if search:
            query = query.filter(
                or_(
                    Student.first_name.ilike(f"%{search}%"),
                    Student.last_name.ilike(f"%{search}%"),
                    Student.student_code.ilike(f"%{search}%"),
                )
            )

        total = query.count()

        students = (
            query.order_by(Student.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        return students, total

    def get_by_id_and_school(
        self,
        student_id: str,
        school_id: str,
    ):
        return (
            self.db.query(Student)
            .filter(
                Student.id == student_id,
                Student.school_id == school_id,
            )
            .first()
        )
