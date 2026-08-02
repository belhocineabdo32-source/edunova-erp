from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.application.identity.services import JwtConfig, TokenPayload
from app.infrastructure.identity import PyJwtTokenIssuer, PyJwtTokenValidator


class TestPyJwtTokenIssuerValidator:
    """HS256 access + refresh token round-trip with key rotation."""

    @pytest.fixture
    def config(self) -> JwtConfig:
        return JwtConfig(
            secret_key="current-secret",
            algorithm="HS256",
            issuer="edunova-iam",
            audience="edunova-app",
            access_token_ttl_minutes=30,
            refresh_token_ttl_days=7,
            verification_keys=("old-secret",),
        )

    @pytest.fixture
    def issuer(self, config: JwtConfig) -> PyJwtTokenIssuer:
        return PyJwtTokenIssuer(config)

    @pytest.fixture
    def validator(self, config: JwtConfig) -> PyJwtTokenValidator:
        return PyJwtTokenValidator(config)

    @pytest.fixture
    def now(self) -> datetime:
        return datetime.now(timezone.utc)

    def test_access_token_roundtrip(
        self,
        issuer: PyJwtTokenIssuer,
        validator: PyJwtTokenValidator,
        now: datetime,
    ):
        payload = TokenPayload(
            sub="user-1",
            sid="session-1",
            jti="access-jti",
            roles=["admin"],
            permissions=["identity:*"],
            username="jdoe",
            tenant_id="tenant-1",
            person_id="person-1",
            token_type="access",
            iat=now,
            exp=now + timedelta(minutes=30),
            iss="edunova-iam",
            aud="edunova-app",
        )
        token = issuer.issue_access_token(payload)
        decoded = validator.validate(token)

        assert decoded is not None
        assert decoded.sub == "user-1"
        assert decoded.sid == "session-1"
        assert decoded.jti == "access-jti"
        assert decoded.roles == ["admin"]
        assert decoded.permissions == ["identity:*"]
        assert decoded.username == "jdoe"
        assert decoded.tenant_id == "tenant-1"
        assert decoded.person_id == "person-1"
        assert decoded.token_type == "access"
        assert decoded.iat is not None
        assert decoded.exp is not None

    def test_refresh_token_roundtrip(
        self,
        issuer: PyJwtTokenIssuer,
        validator: PyJwtTokenValidator,
        now: datetime,
    ):
        payload = TokenPayload(
            sub="user-1",
            jti="refresh-jti",
            token_type="refresh",
            iat=now,
            exp=now + timedelta(days=7),
            iss="edunova-iam",
            aud="edunova-app",
        )
        token = issuer.issue_refresh_token(payload, jti="refresh-jti")
        decoded = validator.validate(token)

        assert decoded is not None
        assert decoded.sub == "user-1"
        assert decoded.jti == "refresh-jti"
        assert decoded.token_type == "refresh"

    def test_issuer_uses_payload_exp_when_provided(
        self,
        issuer: PyJwtTokenIssuer,
        validator: PyJwtTokenValidator,
        now: datetime,
    ):
        """Issuer respects payload.exp when provided; config TTL is the default."""
        payload = TokenPayload(
            sub="user-1",
            token_type="access",
            iat=now,
            exp=now + timedelta(hours=1),  # payload says 1 hour
            iss="edunova-iam",
        )
        token = issuer.issue_access_token(payload)
        decoded = validator.validate(token)

        assert decoded is not None
        # Should use the provided 1-hour exp
        assert decoded.exp is not None
        delta = decoded.exp - now
        assert timedelta(minutes=59) < delta < timedelta(minutes=61)

    def test_issuer_uses_config_ttl_when_no_payload_exp(
        self,
        issuer: PyJwtTokenIssuer,
        validator: PyJwtTokenValidator,
        now: datetime,
    ):
        """Issuer falls back to configured TTL when payload has no exp."""
        payload = TokenPayload(
            sub="user-1",
            token_type="access",
            iat=now,
            iss="edunova-iam",
        )
        # Config says 30 minutes
        token = issuer.issue_access_token(payload)
        decoded = validator.validate(token)

        assert decoded is not None
        # Actual exp should be ~30 minutes from now
        assert decoded.exp is not None
        delta = decoded.exp - now
        assert timedelta(minutes=29) < delta < timedelta(minutes=31)

    def test_validator_rejects_expired_token(
        self,
        issuer: PyJwtTokenIssuer,
        validator: PyJwtTokenValidator,
        now: datetime,
    ):
        past = now - timedelta(hours=1)
        payload = TokenPayload(
            sub="user-1",
            token_type="access",
            iat=past,
            exp=past + timedelta(minutes=10),
            iss="edunova-iam",
        )
        token = issuer.issue_access_token(payload)
        assert validator.validate(token) is None

    def test_validator_rejects_tampered_token(
        self,
        issuer: PyJwtTokenIssuer,
        validator: PyJwtTokenValidator,
        now: datetime,
    ):
        payload = TokenPayload(
            sub="user-1",
            token_type="access",
            iat=now,
            exp=now + timedelta(minutes=30),
            iss="edunova-iam",
        )
        token = issuer.issue_access_token(payload)
        assert validator.validate(token + "x") is None

    def test_validator_rejects_wrong_algorithm(
        self,
        issuer: PyJwtTokenIssuer,
        now: datetime,
    ):
        # Create a validator that only accepts RS256
        config = JwtConfig(secret_key="secret", algorithm="RS256", issuer="edunova-iam")
        validator_rs = PyJwtTokenValidator(config)
        payload = TokenPayload(
            sub="user-1",
            token_type="access",
            iat=now,
            exp=now + timedelta(minutes=30),
            iss="edunova-iam",
        )
        token = issuer.issue_access_token(payload)
        assert validator_rs.validate(token) is None

    def test_validator_rejects_wrong_issuer(
        self,
        issuer: PyJwtTokenIssuer,
        now: datetime,
    ):
        config = JwtConfig(secret_key="secret", issuer="wrong-issuer")
        validator_wrong = PyJwtTokenValidator(config)
        payload = TokenPayload(
            sub="user-1",
            token_type="access",
            iat=now,
            exp=now + timedelta(minutes=30),
            iss="edunova-iam",
        )
        token = issuer.issue_access_token(payload)
        assert validator_wrong.validate(token) is None

    def test_validator_rejects_wrong_audience(
        self,
        issuer: PyJwtTokenIssuer,
        now: datetime,
    ):
        config = JwtConfig(secret_key="secret", issuer="edunova-iam", audience="other-app")
        validator_wrong = PyJwtTokenValidator(config)
        payload = TokenPayload(
            sub="user-1",
            token_type="access",
            iat=now,
            exp=now + timedelta(minutes=30),
            iss="edunova-iam",
        )
        token = issuer.issue_access_token(payload)
        assert validator_wrong.validate(token) is None

    def test_validator_accepts_old_key_during_rotation(
        self,
        config: JwtConfig,
        now: datetime,
    ):
        """Key rotation: validator accepts tokens signed by verification_keys."""
        old_issuer = PyJwtTokenIssuer(
            JwtConfig(secret_key="old-secret", algorithm="HS256", issuer="edunova-iam")
        )
        validator = PyJwtTokenValidator(config)

        payload = TokenPayload(
            sub="user-1",
            token_type="access",
            iat=now,
            exp=now + timedelta(minutes=30),
            iss="edunova-iam",
        )
        old_token = old_issuer.issue_access_token(payload)
        decoded = validator.validate(old_token)

        assert decoded is not None
        assert decoded.sub == "user-1"

    def test_validator_rejects_missing_sub_claim(
        self,
        validator: PyJwtTokenValidator,
    ):
        from jose import jwt
        bad = jwt.encode({"exp": 9999999999, "typ": "access"}, "current-secret", algorithm="HS256")
        assert validator.validate(bad) is None

    def test_validator_rejects_missing_token_type(
        self,
        validator: PyJwtTokenValidator,
        now: datetime,
    ):
        from jose import jwt
        bad = jwt.encode(
            {"sub": "u1", "exp": int((now + timedelta(minutes=30)).timestamp()), "iss": "edunova-iam"},
            "current-secret",
            algorithm="HS256",
        )
        assert validator.validate(bad) is None