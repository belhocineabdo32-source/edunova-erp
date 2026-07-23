from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db

from app.dependencies.oauth2 import oauth2_scheme

from app.core.security import decode_access_token

from app.repositories.user_repository import UserRepository

from app.exceptions.auth import (
    InvalidTokenException,
)

from app.exceptions.users import (
    UserNotFoundException,
)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):

    payload = decode_access_token(token)

    user_id = payload.get("sub")

    if user_id is None:
        raise InvalidTokenException()

    user = UserRepository(db).get(user_id)

    if user is None:
        raise UserNotFoundException()

    return user
