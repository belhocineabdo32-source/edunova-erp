from datetime import datetime, timedelta, UTC
from uuid import uuid4

from jose import JWTError, jwt  # type: ignore[import-untyped]
from pwdlib import PasswordHash

from app.core.config import settings
from app.exceptions.auth import InvalidTokenException

password_hash = PasswordHash.recommended()


# ==========================
# Password
# ==========================


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


# ==========================
# Internal JWT Builder
# ==========================


def _create_token(
    data: dict,
    expires_delta: timedelta,
    token_type: str,
) -> str:

    now = datetime.now(UTC)

    payload = data.copy()

    payload.update(
        {
            "type": token_type,
            "iat": now,
            "exp": now + expires_delta,
            "iss": settings.JWT_ISSUER,
            "aud": settings.JWT_AUDIENCE,
            "jti": str(uuid4()),
        }
    )

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


# ==========================
# Access Token
# ==========================


def create_access_token(data: dict) -> str:

    return _create_token(
        data=data,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        token_type="access",
    )


# ==========================
# Refresh Token
# ==========================


def create_refresh_token(data: dict) -> str:

    return _create_token(
        data=data,
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        token_type="refresh",
    )


# ==========================
# Decode
# ==========================


def decode_token(token: str) -> dict:

    try:
        return jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            audience=settings.JWT_AUDIENCE,
            issuer=settings.JWT_ISSUER,
        )

    except JWTError as exc:
        raise InvalidTokenException() from exc


# ==========================
# Access Validation
# ==========================


def decode_access_token(token: str) -> dict:

    payload = decode_token(token)

    if payload.get("type") != "access":
        raise InvalidTokenException()

    return payload


# ==========================
# Refresh Validation
# ==========================


def decode_refresh_token(token: str) -> dict:

    payload = decode_token(token)

    if payload.get("type") != "refresh":
        raise InvalidTokenException()

    return payload
