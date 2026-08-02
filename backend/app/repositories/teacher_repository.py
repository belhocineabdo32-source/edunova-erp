from sqlalchemy.orm import Session, joinedload

from app.models.teacher import Teacher
from app.models.user import User
from app.repositories.base_repository import BaseRepository


class TeacherRepository(BaseRepository[Teacher]):
    model = Teacher

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def get_by_employee_code(
        self,
        employee_code: str,
    ):
        return (
            self.db.query(Teacher)
            .filter(Teacher.employee_code == employee_code)
            .first()
        )

    def get_by_user_id(
        self,
        user_id: str,
    ):
        return self.db.query(Teacher).filter(Teacher.user_id == user_id).first()

    def get(
        self,
        teacher_id: str,
        school_id: str | None = None,
    ):
        query = (
            self.db.query(Teacher)
            .options(joinedload(Teacher.user))
            .filter(Teacher.id == teacher_id)
        )
        if school_id is not None:
            # Scope to the tenant via the owning user's school_id (ID-008A F4).
            # join(Teacher.user) is required — filtering on User.school_id
            # without a join would build a cartesian product (leak vector).
            query = query.join(Teacher.user).filter(User.school_id == school_id)
        return query.first()

    def paginate(
        self,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
        school_id: str | None = None,
    ):

        query = self.db.query(Teacher).options(joinedload(Teacher.user))

        if school_id is not None:
            query = query.join(Teacher.user).filter(User.school_id == school_id)

        if search:
            query = query.filter(Teacher.employee_code.ilike(f"%{search}%"))

        total = query.count()

        teachers = query.offset((page - 1) * page_size).limit(page_size).all()

        return teachers, total
