from __future__ import annotations

from sqlalchemy.orm import Session, joinedload

from app.models.user import User
from app.models.user_role import UserRole
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.repositories.base_repository import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    # ---------------------------------
    # By Id
    # ---------------------------------

    def get_by_id(
        self,
        user_id: str,
    ) -> User | None:

        return self.get(user_id)

    def get_with_roles(
        self,
        user_id: str,
    ) -> User | None:
        return (
            self.query.options(
                joinedload(User.roles)
                .joinedload(UserRole.role)
                .joinedload(Role.permissions)
                .joinedload(RolePermission.permission)
            )
            .filter(User.id == user_id)
            .first()
        )

    # ---------------------------------
    # By Email
    # ---------------------------------

    def get_by_email(
        self,
        email: str,
    ) -> User | None:

        return self.find_one_by(
            email=email,
        )

    # ---------------------------------
    # Active By Email
    # ---------------------------------

    def get_active_by_email(
        self,
        email: str,
    ) -> User | None:

        return self.find_one_by(
            email=email,
            is_active=True,
        )

    # ---------------------------------
    # Exists Email
    # ---------------------------------

    def exists_email(
        self,
        email: str,
    ) -> bool:

        return self.exists(
            email=email,
        )

    # ---------------------------------
    # List By School
    # ---------------------------------

    def list_by_school(
        self,
        school_id: str,
    ) -> list[User]:

        return self.find_by(
            school_id=school_id,
        )
