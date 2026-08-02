"""BCMP-001 (Teaching BC) — lessons API end-to-end tests.

Covers the ADR-028 §14 exit criteria exercised via HTTP: authorization
unchanged (permission gates), tenant isolation (403 cross-tenant, scoped
lists), lifecycle state conflicts (409), and the full command surface
(create/start/complete/cancel/postpone/reschedule/replace-teacher/note).
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.main import app

SCHOOL_A = "tenant-a"
SCHOOL_B = "tenant-b"

LESSON_PAYLOAD = {
    "group_id": "group-1",
    "lesson_number": 1,
    "level_code": "L1",
    "program_code": "P1",
    "teacher_id": "teacher-1",
    "teacher_name": "Prof. One",
}


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    """File-based SQLite engine with the full schema (identity + business + lessons)."""
    db_path = tmp_path_factory.mktemp("db") / "test_lessons.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        del connection_record
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()
    if db_path.exists():
        db_path.unlink()


@pytest.fixture(autouse=True)
def _clean_tables(test_engine):
    with test_engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys=OFF"))
        for table in Base.metadata.sorted_tables:
            conn.execute(table.delete())
        conn.execute(text("PRAGMA foreign_keys=ON"))
        conn.commit()
    yield


@pytest.fixture
def client(test_engine):
    def override_get_db():
        session = Session(test_engine)
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _provision_user(
    engine,
    email: str,
    password: str,
    *,
    tenant_id: str | None = None,
    permission_codes: tuple[str, ...] = (),
) -> str:
    from app.domains.identity.entities.role import Role
    from app.domains.identity.entities.role_assignment import RoleAssignment
    from app.domains.identity.entities.user import User
    from app.domains.identity.value_objects.email import Email
    from app.domains.identity.value_objects.permission_code import PermissionCode
    from app.domains.shared.audit_info import AuditInfo
    from app.infrastructure.identity import Argon2Hasher
    from app.infrastructure.persistence.identity.role_assignment_repository import (
        SqlAlchemyRoleAssignmentRepository,
    )
    from app.infrastructure.persistence.identity.role_repository import (
        SqlAlchemyRoleRepository,
    )
    from app.infrastructure.persistence.identity.user_repository import (
        SqlAlchemyUserRepository,
    )

    session = Session(engine)
    try:
        now = datetime.now(timezone.utc)
        user_repo = SqlAlchemyUserRepository(session)
        user = User.create(
            email=Email(value=email),
            password_hash=Argon2Hasher().hash(password),
            audit_info=AuditInfo(created_at=now),
        )
        user.activate(now)
        user_repo.add(user)
        session.flush()

        if tenant_id is not None:
            role_repo = SqlAlchemyRoleRepository(session)
            role = role_repo.get_by_name(f"role-{tenant_id}")
            if role is None:
                role = Role.create(
                    name=f"role-{tenant_id}",
                    audit_info=AuditInfo(created_at=now),
                )
                for code in permission_codes:
                    role.add_permission(PermissionCode(value=code))
                role_repo.add(role)
                session.flush()

            assignment_repo = SqlAlchemyRoleAssignmentRepository(session)
            assignment = RoleAssignment.create(
                user_id=user.id,
                role_id=role.id,
                tenant_id=tenant_id,
                audit_info=AuditInfo(created_at=now),
            )
            assignment_repo.add(assignment)
            session.flush()

        session.commit()
        return str(user.id)
    finally:
        session.close()


def _login(client, email: str, password: str) -> str:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _switch(client, token: str, tenant_id: str) -> str:
    resp = client.post(
        "/api/v1/tenants/switch",
        json={"tenant_id": tenant_id},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


class TestLessonsAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/lessons").status_code == 401
        assert client.post("/lessons", json=LESSON_PAYLOAD).status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _login(client, "viewer@example.com", "password1")
        token = _switch(client, token, SCHOOL_A)
        assert client.get("/lessons", headers=_auth(token)).status_code == 403

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "reader@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("teaching.view",),
        )
        token = _login(client, "reader@example.com", "password1")
        token = _switch(client, token, SCHOOL_A)
        resp = client.post("/lessons", json=LESSON_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 403

    def test_requires_update_permission_for_state_changes(self, client, test_engine):
        _provision_user(
            test_engine, "creator@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("teaching.view", "teaching.create"),
        )
        token = _login(client, "creator@example.com", "password1")
        token = _switch(client, token, SCHOOL_A)
        created = client.post("/lessons", json=LESSON_PAYLOAD, headers=_auth(token))
        assert created.status_code == 201, created.text
        lesson_id = created.json()["id"]
        resp = client.post(
            f"/lessons/{lesson_id}/start", headers=_auth(token),
        )
        assert resp.status_code == 403


class TestLessonsLifecycle:
    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("teaching.view", "teaching.create", "teaching.update"),
        )
        token = _login(client, "admin@example.com", "password1")
        token = _switch(client, token, SCHOOL_A)
        return client, token

    def _create(self, client, token, **overrides):
        payload = {**LESSON_PAYLOAD, **overrides}
        resp = client.post("/lessons", json=payload, headers=_auth(token))
        assert resp.status_code == 201, resp.text
        return resp.json()

    def test_create_lesson(self, admin_ctx):
        client, token = admin_ctx
        lesson = self._create(client, token)
        assert lesson["status"] == "SCHEDULED"
        assert lesson["version"] == 1
        assert lesson["group_id"] == "group-1"

    def test_get_lesson(self, admin_ctx):
        client, token = admin_ctx
        lesson = self._create(client, token)
        resp = client.get(f"/lessons/{lesson['id']}", headers=_auth(token))
        assert resp.status_code == 200
        assert resp.json()["id"] == lesson["id"]

    def test_list_lessons(self, admin_ctx):
        client, token = admin_ctx
        self._create(client, token)
        self._create(client, token, lesson_number=2, unit_number=1)
        resp = client.get("/lessons", headers=_auth(token))
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    def test_list_lessons_filter_by_status(self, admin_ctx):
        client, token = admin_ctx
        self._create(client, token)
        self._create(client, token, lesson_number=2)
        # start the second lesson -> IN_PROGRESS
        lessons = client.get("/lessons", headers=_auth(token)).json()
        started = [l for l in lessons if l["lesson_number"] == 2][0]
        resp = client.post(
            f"/lessons/{started['id']}/start", headers=_auth(token),
        )
        assert resp.status_code == 200
        resp = client.get("/lessons?status=IN_PROGRESS", headers=_auth(token))
        assert len(resp.json()) == 1
        resp = client.get("/lessons?group_id=group-1", headers=_auth(token))
        assert len(resp.json()) == 2

    def test_full_lifecycle(self, admin_ctx):
        client, token = admin_ctx
        lesson = self._create(client, token)

        resp = client.post(f"/lessons/{lesson['id']}/start", headers=_auth(token))
        assert resp.status_code == 200
        assert resp.json()["status"] == "IN_PROGRESS"

        resp = client.post(
            f"/lessons/{lesson['id']}/complete",
            json={"topic": "algebra basics", "materials_covered": "chapter 1"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "COMPLETED"
        assert resp.json()["topic"] == "algebra basics"
        assert resp.json()["version"] == 3

    def test_cancel_and_postpone(self, admin_ctx):
        client, token = admin_ctx
        lesson = self._create(client, token)

        resp = client.post(
            f"/lessons/{lesson['id']}/postpone",
            json={"reason": "teacher sick"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "POSTPONED"
        assert resp.json()["postponement_reason"] == "teacher sick"

        lesson = self._create(client, token, lesson_number=2)
        resp = client.post(
            f"/lessons/{lesson['id']}/cancel",
            json={"reason": "no group"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "CANCELLED"
        assert resp.json()["cancellation_reason"] == "no group"

    def test_reschedule_and_replace_teacher_and_note(self, admin_ctx):
        client, token = admin_ctx
        lesson = self._create(client, token)

        resp = client.put(
            f"/lessons/{lesson['id']}/teacher",
            json={
                "substitute_teacher_id": "teacher-2",
                "substitute_teacher_name": "Prof. Two",
            },
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["substitute_teacher_id"] == "teacher-2"

        resp = client.post(
            f"/lessons/{lesson['id']}/note",
            json={"note": "covered chapter 2"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["teacher_notes"] == "covered chapter 2"

        resp = client.post(
            f"/lessons/{lesson['id']}/reschedule",
            json={
                "date": "2026-09-01T09:00:00Z",
                "start_time": "2026-09-01T09:00:00Z",
            },
            headers=_auth(token),
        )
        # reschedule requires POSTPONED (POSTPONED -> SCHEDULED is the legal path)
        assert resp.status_code == 409, resp.text

        client.post(f"/lessons/{lesson['id']}/postpone", json={}, headers=_auth(token))
        resp = client.post(
            f"/lessons/{lesson['id']}/reschedule",
            json={
                "date": "2026-09-01T09:00:00Z",
                "start_time": "2026-09-01T09:00:00Z",
            },
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "SCHEDULED"

    def test_invalid_state_transition_conflicts(self, admin_ctx):
        client, token = admin_ctx
        lesson = self._create(client, token)
        # POSTPONED -> IN_PROGRESS is not a legal transition (domain rule)
        client.post(
            f"/lessons/{lesson['id']}/postpone", json={}, headers=_auth(token),
        )
        resp = client.post(f"/lessons/{lesson['id']}/start", headers=_auth(token))
        assert resp.status_code == 409

    def test_not_found(self, admin_ctx):
        client, token = admin_ctx
        resp = client.get("/lessons/nonexistent-id", headers=_auth(token))
        assert resp.status_code == 404
        resp = client.post(
            "/lessons/nonexistent-id/start", headers=_auth(token),
        )
        assert resp.status_code == 404


class TestLessonsTenantIsolation:
    @pytest.fixture
    def two_tenants(self, client, test_engine):
        _provision_user(
            test_engine, "admin-a@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("teaching.view", "teaching.create", "teaching.update"),
        )
        _provision_user(
            test_engine, "admin-b@example.com", "password1",
            tenant_id=SCHOOL_B,
            permission_codes=("teaching.view", "teaching.create", "teaching.update"),
        )
        token_a = _switch(client, _login(client, "admin-a@example.com", "password1"), SCHOOL_A)
        token_b = _switch(client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B)
        return client, token_a, token_b

    def test_cross_tenant_read_is_forbidden(self, two_tenants):
        client, token_a, token_b = two_tenants
        resp = client.post("/lessons", json=LESSON_PAYLOAD, headers=_auth(token_a))
        lesson_id = resp.json()["id"]

        resp = client.get(f"/lessons/{lesson_id}", headers=_auth(token_b))
        assert resp.status_code == 403

        resp = client.post(f"/lessons/{lesson_id}/start", headers=_auth(token_b))
        assert resp.status_code == 403

    def test_list_is_tenant_scoped(self, two_tenants):
        client, token_a, token_b = two_tenants
        client.post("/lessons", json=LESSON_PAYLOAD, headers=_auth(token_a))
        client.post(
            "/lessons", json={**LESSON_PAYLOAD, "lesson_number": 2},
            headers=_auth(token_b),
        )
        resp_a = client.get("/lessons", headers=_auth(token_a))
        resp_b = client.get("/lessons", headers=_auth(token_b))
        assert [l["lesson_number"] for l in resp_a.json()] == [1]
        assert [l["lesson_number"] for l in resp_b.json()] == [2]
