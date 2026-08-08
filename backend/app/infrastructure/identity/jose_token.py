from __future__ import annotations

from datetime import datetime, timezone

from jose import jwt  # type: ignore[import-untyped]
from jose.exceptions import JWTError  # type: ignore[import-untyped]

from app.application.identity.services.token_service import (
    ITokenIssuer,
    ITokenValidator,
    JwtConfig,
    TokenPayload,
)


def _to_epoch(value: datetime | None) -> int | None:
    if value is None:
        return None
    return int(value.timestamp())


def _from_epoch(value: int | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromtimestamp(value, tz=timezone.utc)


class PyJwtTokenIssuer(ITokenIssuer):
    """Signs access + refresh JWTs (python-jose, HS256)."""

    def __init__(self, config: JwtConfig) -> None:
        self._config = config

    def issue_access_token(self, payload: TokenPayload) -> str:
        return jwt.encode(
            self._build_claims(payload, default_ttl_minutes=self._config.access_token_ttl_minutes),
            self._config.secret_key,
            algorithm=self._config.algorithm,
        )

    def issue_refresh_token(self, payload: TokenPayload, jti: str | None = None) -> str:
        claims = self._build_claims(
            payload, default_ttl_minutes=self._config.refresh_token_ttl_days * 24 * 60
        )
        if jti is not None:
            claims["jti"] = jti
        elif payload.jti is not None:
            claims["jti"] = payload.jti
        return jwt.encode(
            claims, self._config.secret_key, algorithm=self._config.algorithm
        )

    def _build_claims(
        self, payload: TokenPayload, default_ttl_minutes: int
    ) -> dict[str, object]:
        issued_at = payload.iat or datetime.now(timezone.utc)
        claims: dict[str, object] = {
            "sub": payload.sub,
            "typ": payload.token_type,
            "iat": _to_epoch(issued_at),
            "exp": _to_epoch(payload.exp)
            or (int(issued_at.timestamp()) + default_ttl_minutes * 60),
        }
        if payload.sid is not None:
            claims["sid"] = payload.sid
        if payload.jti is not None:
            claims["jti"] = payload.jti
        if payload.roles:
            claims["roles"] = payload.roles
        if payload.permissions:
            claims["permissions"] = payload.permissions
        if payload.username is not None:
            claims["username"] = payload.username
        if payload.tenant_id is not None:
            claims["tenant_id"] = payload.tenant_id
        if payload.snapshot_version is not None:
            claims["snapshot_version"] = payload.snapshot_version
        if payload.person_id is not None:
            claims["person_id"] = payload.person_id
        if payload.iss or self._config.issuer:
            claims["iss"] = payload.iss or self._config.issuer
        if payload.aud or self._config.audience:
            claims["aud"] = payload.aud or self._config.audience
        return claims


class PyJwtTokenValidator(ITokenValidator):
    """Validates access + refresh JWTs (python-jose, HS256).

    Accepts tokens signed by the current ``secret_key`` or any
    ``verification_keys`` entry (key rotation window).
    """

    def __init__(self, config: JwtConfig) -> None:
        self._config = config

    def validate(self, token: str) -> TokenPayload | None:
        keys = [self._config.secret_key, *self._config.verification_keys]
        last_error: Exception | None = None
        for key in keys:
            decoded = self._try_decode(token, key)
            if decoded is not None:
                return decoded
            last_error = None
        del last_error
        return None

    def _try_decode(self, token: str, key: str) -> TokenPayload | None:
        options: dict[str, object] = {
            "verify_exp": True,
            "verify_iat": True,
            "verify_iss": True,
            "verify_aud": self._config.audience is not None,
        }
        kwargs: dict[str, object] = {"options": options}
        if self._config.issuer:
            kwargs["issuer"] = self._config.issuer
        if self._config.audience:
            kwargs["audience"] = self._config.audience
        try:
            claims = jwt.decode(
                token, key, algorithms=[self._config.algorithm], **kwargs
            )
        except JWTError:
            return None
        except Exception:
            return None
        sub = claims.get("sub")
        if not isinstance(sub, str) or not sub:
            return None
        typ = claims.get("typ")
        if not isinstance(typ, str) or not typ:
            return None
        return TokenPayload(
            sub=sub,
            sid=_as_str(claims.get("sid")),
            jti=_as_str(claims.get("jti")),
            roles=_as_str_list(claims.get("roles")),
            permissions=_as_str_list(claims.get("permissions")),
            username=_as_str(claims.get("username")),
            tenant_id=_as_str(claims.get("tenant_id")),
            person_id=_as_str(claims.get("person_id")),
            snapshot_version=_as_str(claims.get("snapshot_version")),
            token_type=typ,
            iat=_from_epoch(claims.get("iat")),
            exp=_from_epoch(claims.get("exp")),
            iss=_as_str(claims.get("iss")),
            aud=_as_str(claims.get("aud")),
        )


def _as_str(value: object) -> str | None:
    if value is None:
        return None
    return str(value)


def _as_str_list(value: object) -> list[str]:
    if not isinstance(value, (list, tuple)):
        return []
    return [str(item) for item in value]