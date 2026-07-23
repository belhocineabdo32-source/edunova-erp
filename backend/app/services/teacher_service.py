from math import ceil

from app.core.security import hash_password

from app.models.teacher import Teacher
from app.models.user import User
from app.models.user_role import UserRole

from app.repositories.teacher_repository import TeacherRepository
from app.repositories.user_repository import UserRepository
from app.repositories.role_repository import RoleRepository

from app.schemas.teacher import (
    TeacherCreate,
    TeacherUpdate,
    TeacherResponse,
)


class TeacherService:
    def __init__(self, db):

        self.db = db

        self.teacher_repo = TeacherRepository(db)
        self.user_repo = UserRepository(db)
        self.role_repo = RoleRepository(db)

    def to_response(
        self,
        teacher: Teacher,
    ) -> TeacherResponse:

        return TeacherResponse(
            id=teacher.id,
            user_id=teacher.user_id,
            employee_code=teacher.employee_code,
            first_name=teacher.user.first_name,
            last_name=teacher.user.last_name,
            email=teacher.user.email,
            phone=teacher.user.phone,
            specialization=teacher.specialization,
            qualification=teacher.qualification,
            hire_date=teacher.hire_date,
            salary=teacher.salary,
            is_active=teacher.user.is_active,
            created_at=teacher.created_at,
        )

    def create(
        self,
        school_id: str,
        data: TeacherCreate,
    ):

        if self.user_repo.exists_email(data.email):
            raise ValueError("Email already exists.")

        if self.teacher_repo.get_by_employee_code(data.employee_code):
            raise ValueError("Employee code already exists.")

        role = self.role_repo.get_by_name("Teacher")

        if role is None:
            raise ValueError("Teacher role not found.")

        try:
            user = User(
                school_id=school_id,
                first_name=data.first_name,
                last_name=data.last_name,
                email=data.email,
                phone=data.phone,
                password_hash=hash_password(data.password),
            )

            self.db.add(user)

            self.db.flush()

            self.db.add(
                UserRole(
                    user_id=user.id,
                    role_id=role.id,
                )
            )

            teacher = Teacher(
                user_id=user.id,
                employee_code=data.employee_code,
                specialization=data.specialization,
                qualification=data.qualification,
                hire_date=data.hire_date,
                salary=data.salary,
            )

            self.db.add(teacher)

            self.db.commit()

            self.db.refresh(teacher)

            return self.to_response(teacher)

        except Exception:
            self.db.rollback()

            raise

    def get(
        self,
        teacher_id: str,
    ):

        teacher = self.teacher_repo.get(teacher_id)

        if teacher is None:
            return None

        return self.to_response(teacher)

    def list(
        self,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
    ):

        teachers, total = self.teacher_repo.paginate(
            page=page,
            page_size=page_size,
            search=search,
        )

        return {
            "items": [self.to_response(t) for t in teachers],
            "page": page,
            "page_size": page_size,
            "total": total,
            "pages": ceil(total / page_size) if total else 0,
        }

    def update(
        self,
        teacher: Teacher,
        data: TeacherUpdate,
    ):

        values = data.model_dump(exclude_unset=True)

        user_fields = {
            "first_name",
            "last_name",
            "phone",
            "is_active",
        }

        for key, value in values.items():
            if key in user_fields:
                setattr(
                    teacher.user,
                    key,
                    value,
                )
            else:
                setattr(
                    teacher,
                    key,
                    value,
                )

        self.db.commit()

        self.db.refresh(teacher)

        return self.to_response(teacher)

    def delete(
        self,
        teacher: Teacher,
    ):

        user = teacher.user

        self.db.delete(teacher)

        if user:
            self.db.delete(user)

        self.db.commit()
