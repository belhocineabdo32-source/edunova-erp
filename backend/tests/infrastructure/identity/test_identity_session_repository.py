from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from app.domains.identity.entities.session import Session as IdentitySession
from app.domains.identity.entities.user import User
from app.domains.identity.identifiers import RefreshTokenId
from app.domains.identity.repositories.identity_repositories import ISessionRepository
from app.domains.identity.value_objects.email import Email
from app.domains.shared.exceptions import ConflictError


def make_session(user: User, token_hash: str = "token-hash") -> IdentitySession:
    now = datetime.now(timezone.utc)
    return IdentitySession.create(
        user_id=user.id,
        refresh_token_id=RefreshTokenId(str(uuid4())),
        refresh_token_hash=token_hash,
        issued_at=now,
        expires_at=now + timedelta(days=7),
        ip_address="127.0.0.1",
        user_agent="pytest",
    )


class TestSqlAlchemySessionRepository:
    def test_implements_repository_contract(self, identity_session_repo):
        assert isinstance(identity_session_repo, ISessionRepository)

    def test_add_load_and_active_queries(self, user_repo, identity_session_repo, session):
        user = User.create(email=Email(value="session@example.com"))
        user_repo.add(user)
        identity = make_session(user)
        identity_session_repo.add(identity)
        session.flush()

        loaded = identity_session_repo.get_by_id(identity.id)
        assert loaded is not None
        assert loaded.refresh_token_hash == "token-hash"
        assert identity_session_repo.get(str(identity.id)).id == identity.id
        assert identity_session_repo.get_by_refresh_token_hash("token-hash").id == identity.id
        assert identity_session_repo.exists_by_id(identity.id) is True
        assert identity_session_repo.exists(refresh_token_hash="token-hash") is True
        assert [item.id for item in identity_session_repo.list_active_by_user(user.id)] == [identity.id]

    def test_list_by_user_returns_all_sessions(self, user_repo, identity_session_repo, session):
        user = User.create(email=Email(value="all-session@example.com"))
        user_repo.add(user)
        active = make_session(user, "active-token")
        revoked = make_session(user, "revoked-token")
        revoked.revoke(datetime.now(timezone.utc))
        for identity in (active, revoked):
            identity_session_repo.add(identity)
        session.flush()

        assert {item.id for item in identity_session_repo.list_by_user(user.id)} == {
            active.id,
            revoked.id,
        }

    def test_list_by_user_returns_empty_when_no_sessions(
        self, user_repo, identity_session_repo, session
    ):
        user = User.create(email=Email(value="no-session@example.com"))
        user_repo.add(user)
        session.flush()

        assert identity_session_repo.list_by_user(user.id) == []

    def test_active_query_excludes_revoked_and_expired_sessions(
        self, user_repo, identity_session_repo, session
    ):
        user = User.create(email=Email(value="inactive-session@example.com"))
        user_repo.add(user)
        revoked = make_session(user, "revoked")
        revoked.revoke(datetime.now(timezone.utc))
        expired = make_session(user, "expired")
        expired.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        for identity in (revoked, expired):
            identity_session_repo.add(identity)
        session.flush()

        assert identity_session_repo.list_active_by_user(user.id) == []

    def test_update_concurrency_unique_hash_and_remove(
        self, user_repo, identity_session_repo, session
    ):
        user = User.create(email=Email(value="update-session@example.com"))
        user_repo.add(user)
        identity = make_session(user)
        identity_session_repo.add(identity)
        session.flush()

        first = identity_session_repo.get_by_id(identity.id)
        second = identity_session_repo.get_by_id(identity.id)
        assert first is not None and second is not None
        first.touch(datetime.now(timezone.utc))
        identity_session_repo.update(first)
        session.flush()
        assert identity_session_repo.get_by_id(identity.id).version == 2
        session.commit()

        second.touch(datetime.now(timezone.utc))
        with pytest.raises(ConflictError):
            identity_session_repo.update(second)

        with pytest.raises(IntegrityError):
            identity_session_repo.add(make_session(user, "token-hash"))

        session.rollback()
        identity = identity_session_repo.get_by_id(identity.id)
        assert identity is not None
        identity_session_repo.remove(identity)
        session.flush()
        assert identity_session_repo.get_by_id(identity.id) is None
