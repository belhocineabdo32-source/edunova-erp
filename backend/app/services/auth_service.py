from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_password,
)

from app.exceptions.auth import InvalidCredentialsException
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenResponse
from app.services.base_service import BaseService


class AuthService(BaseService):
    def __init__(
        self,
        db: Session,
    ) -> None:

        super().__init__(db)

        self.users = UserRepository(db)

    def login(
        self,
        email: str,
        password: str,
    ) -> TokenResponse:

        user = self.users.get_active_by_email(email)

        if user is None:
            raise InvalidCredentialsException()

        if not verify_password(
            password,
            user.password_hash,
        ):
            raise InvalidCredentialsException()

        with self.uow:
            user.last_login = datetime.now(UTC)

            self.users.update(user)

            self.uow.commit()

        access_token = create_access_token(
            {
                "sub": user.id,
                "school_id": user.school_id,
            }
        )

        refresh_token = create_refresh_token(
            {
                "sub": user.id,
                "school_id": user.school_id,
            }
        )

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )
