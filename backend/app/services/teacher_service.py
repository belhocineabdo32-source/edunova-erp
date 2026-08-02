from math import ceil

from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.models.teacher import Teacher
from app.models.user import User
from app.repositories.teacher_repository import TeacherRepository
from app.schemas.teacher import (
    TeacherCreate,
    TeacherResponse,
    TeacherUpdate,
)

# Legacy credential marker (ID-008): the Identity platform owns credentials
# (identity_credentials). The legacy `users` row is retained only as the
# business FK anchor for the Teacher aggregate, so its NOT NULL
# `password_hash` column carries this non-verifiable sentinel instead of a
# usable hash. Nothing authenticates against the legacy table anymore.
LEGACY_AUTH_DISABLED_HASH = "!legacy-auth-disabled"


class TeacherService:
    def __init__(self, db):

        self.db = db

        self.teacher_repo = TeacherRepository(db)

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

        if (
            self.db.query(User)
            .filter(User.email == str(data.email))
            .first()
            is not None
        ):
            raise ValueError("Email already exists.")

        if self.teacher_repo.get_by_employee_code(data.employee_code):
            raise ValueError("Employee code already exists.")

        try:
            user = User(
                school_id=school_id,
                first_name=data.first_name,
                last_name=data.last_name,
                email=str(data.email),
                phone=data.phone,
                password_hash=LEGACY_AUTH_DISABLED_HASH,
                is_active=True,
            )

            self.db.add(user)

            self.db.flush()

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

    def get_owned(
        self,
        teacher_id: str,
        school_id: str,
    ) -> Teacher | None:
        """Fetch a teacher and enforce tenant ownership (ID-008A F4).

        Returns the teacher when it belongs to ``school_id``; raises 403 for
        cross-tenant access (the record exists in another tenant). Returns
        None when no such teacher exists.
        """
        teacher = self.teacher_repo.get(teacher_id)
        if teacher is None:
            return None
        if teacher.user.school_id != school_id:
            raise ForbiddenHTTP(
                "Cross-tenant teacher access is not permitted",
            )
        return teacher

    def get(
        self,
        teacher_id: str,
        school_id: str | None = None,
    ):

        teacher = self.teacher_repo.get(teacher_id, school_id=school_id)

        if teacher is None:
            return None

        return self.to_response(teacher)

    def list(
        self,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
        school_id: str | None = None,
    ):

        teachers, total = self.teacher_repo.paginate(
            page=page,
            page_size=page_size,
            search=search,
            school_id=school_id,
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
