from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.entities.session import Session as IdentitySession
from app.domains.identity.entities.user import User
from app.domains.identity.identifiers import RefreshTokenId
from app.domains.identity.repositories.identity_repositories import IUserRepository
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.password_hash import PasswordHash
from app.domains.identity.value_objects.username import Username
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.identity.tables import (
    identity_credentials_table,
    identity_role_assignments_table,
    identity_sessions_table,
    identity_users_table,
)

PASSWORD_HASH = "$argon2id$v=19$m=65536,t=3,p=1$c29tZXNhbHQ$c2VjdXJlLXBhc3N3b3JkLWhhc2g"


def make_user(
    email: str = "ada@example.com", username: str | None = "ada"
) -> User:
    now = datetime.now(timezone.utc)
    return User.create(
        email=Email(value=email),
        username=Username(value=username) if username else None,
        password_hash=PasswordHash(value=PASSWORD_HASH),
        audit_info=AuditInfo(created_at=now),
        now=now,
    )


class TestSqlAlchemyUserRepository:
    def test_implements_repository_contract(self, user_repo):
        assert isinstance(user_repo, IUserRepository)

    def test_add_and_loads_owned_credentials(self, user_repo, session):
        user = make_user()
        user_repo.add(user)
        session.flush()

        loaded = user_repo.get_by_id(user.id)

        assert loaded is not None
        assert loaded.id == user.id
        assert loaded.email == user.email
        assert loaded.username == user.username
        assert loaded.audit_info.created_at == user.audit_info.created_at
        assert len(loaded.credentials) == 1
        assert loaded.credentials[0].password_hash == user.credentials[0].password_hash
        assert loaded.version == 1

    def test_lookup_and_existence_queries(self, user_repo, session):
        user = make_user()
        user_repo.add(user)
        session.flush()

        assert user_repo.get(str(user.id)).id == user.id
        assert user_repo.get_by_email(user.email).id == user.id
        assert user_repo.get_by_username(user.username).id == user.id
        assert user_repo.exists_by_id(user.id) is True
        assert user_repo.exists_by_email(user.email) is True
        assert user_repo.exists_by_username(user.username) is True
        assert user_repo.exists(email=str(user.email)) is True
        assert user_repo.get("missing") is None

    def test_update_replaces_credentials_and_advances_version(self, user_repo, session):
        user = make_user()
        user_repo.add(user)
        session.flush()

        loaded = user_repo.get_by_id(user.id)
        assert loaded is not None
        loaded.activate(datetime.now(timezone.utc))
        loaded.change_password(
            PasswordHash(value=PASSWORD_HASH + "updated"), datetime.now(timezone.utc)
        )
        user_repo.update(loaded)
        session.flush()

        reloaded = user_repo.get_by_id(user.id)
        assert reloaded is not None
        assert reloaded.version == 3
        assert reloaded.credentials[0].password_version == 2
        assert str(reloaded.credentials[0].password_hash).endswith("updated")

    def test_update_detects_optimistic_concurrency_conflict(self, user_repo, session):
        user = make_user()
        user_repo.add(user)
        session.flush()

        first = user_repo.get_by_id(user.id)
        second = user_repo.get_by_id(user.id)
        assert first is not None and second is not None
        first.activate(datetime.now(timezone.utc))
        user_repo.update(first)
        session.flush()

        second.activate(datetime.now(timezone.utc))
        with pytest.raises(ConflictError):
            user_repo.update(second)

    def test_unique_email_and_username_constraints(self, user_repo, session):
        user_repo.add(make_user())
        session.flush()

        with pytest.raises(IntegrityError):
            user_repo.add(make_user(email="ada@example.com", username="another"))

        session.rollback()
        user_repo.add(make_user(email="grace@example.com", username="grace"))
        session.flush()
        with pytest.raises(IntegrityError):
            user_repo.add(make_user(email="lin@example.com", username="grace"))

    def test_remove_deletes_user_and_credentials(self, user_repo, session):
        user = make_user()
        user_repo.add(user)
        session.flush()

        user_repo.remove(user)
        session.flush()

        assert user_repo.get_by_id(user.id) is None
        assert session.execute(select(identity_credentials_table.c.id)).all() == []

    def test_user_foreign_key_cascades_to_owned_identity_records(
        self,
        user_repo,
        role_repo,
        role_assignment_repo,
        identity_session_repo,
        session,
    ):
        user = make_user()
        role = Role.create(name="registrar")
        user_repo.add(user)
        role_repo.add(role)
        assignment = RoleAssignment.create(user_id=user.id, role_id=role.id)
        role_assignment_repo.add(assignment)
        now = datetime.now(timezone.utc)
        identity_session_repo.add(
            IdentitySession.create(
                user_id=user.id,
                refresh_token_id=RefreshTokenId(str(uuid4())),
                refresh_token_hash="refresh-token-hash",
                issued_at=now,
                expires_at=now.replace(year=now.year + 1),
            )
        )
        session.flush()

        session.execute(delete(identity_users_table).where(identity_users_table.c.id == str(user.id)))
        session.flush()

        assert session.execute(select(identity_credentials_table.c.id)).all() == []
        assert session.execute(select(identity_role_assignments_table.c.id)).all() == []
        assert session.execute(select(identity_sessions_table.c.id)).all() == []

    def test_unit_of_work_commit_and_rollback(self, engine, user_repo, uow):
        committed = make_user()
        user_repo.add(committed)
        uow.commit()

        from app.infrastructure.persistence.identity.user_repository import (
            SqlAlchemyUserRepository,
        )

        with_session = Session(engine)
        try:
            assert SqlAlchemyUserRepository(with_session).get_by_id(committed.id) is not None
        finally:
            with_session.close()

        rolled_back = make_user(email="rollback@example.com", username="rollback")
        user_repo.add(rolled_back)
        uow.rollback()
        with_session = Session(engine)
        try:
            assert SqlAlchemyUserRepository(with_session).get_by_id(rolled_back.id) is None
        finally:
            with_session.close()
