from sqlalchemy.orm import Session

from app.models.user_role import UserRole
from app.repositories.base_repository import BaseRepository


class UserRoleRepository(BaseRepository[UserRole]):
    model = UserRole

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def exists_by_user_and_role(
        self,
        user_id: str,
        role_id: str,
    ) -> bool:
        return (
            self.db.query(UserRole)
            .filter(
                UserRole.user_id == user_id,
                UserRole.role_id == role_id,
            )
            .first()
            is not None
        )

    def get_roles_by_user(
        self,
        user_id: str,
    ):
        return (
            self.db.query(UserRole)
            .filter(
                UserRole.user_id == user_id,
            )
            .all()
        )
