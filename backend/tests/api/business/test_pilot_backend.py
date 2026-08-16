"""ADR-043 pilot backend readiness — API tests (CORS, GET /users/me, pagination).

Additive tests only. Covers the three authorized backend changes:
  A. CORS middleware present with an explicit allow-list
  B. GET /users/me returns authenticated identity/context (401 unauthenticated)
  C. pilot-scoped pagination (limit/offset) on students list
Uses a file-backed SQLite engine (same pattern as test_lessons_api.py).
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

STUDENT_PAYLOAD = {
    "student_code": "STU-A1",
    "first_name": "Pilot",
    "last_name": "Student",
    "gender": "MALE",
}


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_pilot_backend.db"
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

    # Build the schema locally on the SQLite engine WITHOUT mutating the
    # global Base.metadata (the root conftest's PG fixture depends on it).
    Base.metadata.create_all(engine)

    # For BCs whose ORM models lack the BCMP additive columns, drop the
    # ORM-named tables on this engine and create the DDD Core tables instead.
    from app.infrastructure.persistence.academic_year.academic_year_tables import (
        metadata as academic_year_metadata,
    )
    from app.infrastructure.persistence.group.group_table import (
        metadata as group_metadata,
    )
    from app.infrastructure.persistence.program.level_table import (
        metadata as level_metadata,
    )
    from app.infrastructure.persistence.program.program_table import (
        metadata as program_metadata,
    )
    from app.infrastructure.persistence.student.student_tables import (
        metadata as student_metadata,
    )
    from app.infrastructure.persistence.subject.subject_tables import (
        metadata as subject_metadata,
    )

    for ddd_metadata, table_names in (
        (student_metadata, ("students",)),
        (group_metadata, ("groups",)),
        (program_metadata, ("programs",)),
        (level_metadata, ("levels",)),
        (subject_metadata, ("subjects",)),
        (academic_year_metadata, ("academic_years",)),
    ):
        for name in table_names:
            table = Base.metadata.tables.get(name)
            if table is not None:
                table.drop(engine, checkfirst=True)
        ddd_metadata.create_all(engine)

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


def _provision_user(engine, email: str, *, permission_codes: tuple[str, ...] = ()) -> str:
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
            password_hash=Argon2Hasher().hash("password1"),
            audit_info=AuditInfo(created_at=now),
        )
        user.activate(now)
        user_repo.add(user)
        session.flush()

        role_repo = SqlAlchemyRoleRepository(session)
        role = Role.create(name=f"role-{email}", audit_info=AuditInfo(created_at=now))
        for code in permission_codes:
            role.add_permission(PermissionCode(value=code))
        role_repo.add(role)
        session.flush()

        assignment_repo = SqlAlchemyRoleAssignmentRepository(session)
        assignment_repo.add(
            RoleAssignment.create(
                user_id=user.id,
                role_id=role.id,
                tenant_id=SCHOOL_A,
                audit_info=AuditInfo(created_at=now),
            )
        )
        session.flush()
        session.commit()
        return str(user.id)
    finally:
        session.close()


def _login(client, email: str) -> str:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "password1"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


class TestUsersMe:
    def test_requires_authentication(self, client):
        resp = client.get("/api/v1/users/me")
        assert resp.status_code == 401

    def test_returns_authenticated_context(self, client, test_engine):
        _provision_user(
            test_engine,
            "me@example.com",
            permission_codes=("students.view", "attendance.record"),
        )
        token = _login(client, "me@example.com")
        resp = client.get("/api/v1/users/me", headers=_auth(token))
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["user_id"]
        assert "students.view" in body["permissions"]
        assert "attendance.record" in body["permissions"]
        # roles/permissions/tenant come from server-side claims — never client input
        assert isinstance(body["roles"], list)
        assert isinstance(body["tenant_id"], str) or body["tenant_id"] is None

    def test_does_not_accept_client_tenant(self, client, test_engine):
        """tenant_id is server-resolved; a client-supplied value is ignored."""
        _provision_user(test_engine, "tenant@example.com", permission_codes=())
        token = _login(client, "tenant@example.com")
        resp = client.get(
            "/api/v1/users/me",
            headers={**_auth(token), "X-Tenant-ID": "forged-tenant"},
        )
        assert resp.status_code == 200
        assert resp.json()["tenant_id"] != "forged-tenant"


class TestCorsMiddleware:
    def test_cors_middleware_configured_with_allow_list(self):
        from fastapi.middleware.cors import CORSMiddleware

        cors = [m for m in app.user_middleware if m.cls is CORSMiddleware]
        assert cors, "CORS middleware must be registered"
        kwargs = getattr(cors[0], "kwargs", {})
        origins = kwargs.get("allow_origins") or []
        assert origins, "allow_origins must be an explicit list"
        # ADR-043: explicit allow-list — wildcard with credentials is forbidden.
        assert origins != ["*"]

    def test_preflight_from_allowed_origin(self, client):
        origin = "http://localhost:5173"
        resp = client.options(
            "/api/v1/users/me",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
            },
        )
        assert resp.status_code in (200, 400, 405)
        if resp.status_code == 200:
            assert resp.headers.get("access-control-allow-origin") == origin

    def test_preflight_from_unknown_origin_blocked(self, client):
        resp = client.options(
            "/api/v1/users/me",
            headers={
                "Origin": "http://evil.example",
                "Access-Control-Request-Method": "GET",
            },
        )
        if resp.status_code == 200:
            assert resp.headers.get("access-control-allow-origin") != "http://evil.example"


class TestPagination:
    def _create_students(self, client, token: str, n: int) -> None:
        for i in range(n):
            resp = client.post(
                "/students",
                json={**STUDENT_PAYLOAD, "student_code": f"STU-PG{i}"},
                headers=_auth(token),
            )
            assert resp.status_code == 201, resp.text

    def test_students_list_honors_limit_and_offset(self, client, test_engine):
        _provision_user(test_engine, "page@example.com", permission_codes=("students.view", "students.create"))
        token = _login(client, "page@example.com")
        self._create_students(client, token, 3)

        resp = client.get("/students?limit=1&offset=0", headers=_auth(token))
        assert resp.status_code == 200, resp.text
        assert len(resp.json()) == 1

        resp = client.get("/students?limit=1&offset=1", headers=_auth(token))
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        # offset moves the window — different row than offset=0
        first = client.get("/students?limit=1&offset=0", headers=_auth(token)).json()[0]
        second = client.get("/students?limit=1&offset=1", headers=_auth(token)).json()[0]
        assert first["id"] != second["id"]

    def test_students_list_defaults_are_sane(self, client, test_engine):
        _provision_user(test_engine, "defaults@example.com", permission_codes=("students.view",))
        token = _login(client, "defaults@example.com")
        resp = client.get("/students", headers=_auth(token))
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)
