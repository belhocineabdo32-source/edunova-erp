"""BCMP-005 (Attendance BC) — attendance API end-to-end tests (ADR-032 §5/§10).

Covers (legacy surface preserved verbatim — 4 endpoints / no version in
payloads / same permission codes): authorization gates (attendance.view/
create/record), create-list session parity, the full RecordAttendance
invariant matrix (duplicate 409, non-ACTIVE enrollment 409, enrollment↔
session group mismatch 422, missing enrollment/session 404), tenant
isolation (cross-tenant enrollment ownership probe → 403, tenant-scoped
lists), and the lowercase-API ↔ PG-name-token schema-boundary mapping.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.main import app

SCHOOL_A = "tenant-a"
SCHOOL_B = "tenant-b"

ADMIN_CODES = ("attendance.view", "attendance.create", "attendance.record")


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_attendance_api.db"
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
        for table in reversed(Base.metadata.sorted_tables):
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


from tests.api.business.test_groups_api import (
    _login,
    _provision_user,
    _switch,
)


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _seed_group(
    engine, group_id="grp-a", tenant=SCHOOL_A, code="G-1",
) -> None:
    from app.models.group import Group, GroupStatus

    session = Session(engine)
    try:
        session.add(
            Group(
                id=group_id, school_id=tenant, tenant_id=tenant, version=1,
                subject_id="subj-1", program_id="prog-1", level_id="lvl-1",
                code=code, name="Alpha", status=GroupStatus.ACTIVE,
            )
        )
        session.commit()
    finally:
        session.close()


def _seed_enrollment(
    engine,
    enrollment_id="enr-a",
    tenant=SCHOOL_A,
    status="ACTIVE",
    current_group_id="grp-a",
) -> None:
    from app.models.enrollment import Enrollment, EnrollmentStatus

    session = Session(engine)
    try:
        session.add(
            Enrollment(
                id=enrollment_id, school_id=tenant, tenant_id=tenant, version=1,
                student_id="stu-1", subject_id="subj-1", program_id="prog-1",
                level_id="lvl-1", current_group_id=current_group_id,
                status=EnrollmentStatus(status.lower()),
            )
        )
        session.commit()
    finally:
        session.close()


def _create_session(client, token, group_id="grp-a", **overrides) -> dict:
    payload = {
        "group_id": group_id,
        "starts_at": "2026-08-03T09:00:00",
        "duration_minutes": 60,
        "room": "R1",
        "lesson": "Algebra",
        "homework": None,
        "notes": None,
    }
    payload.update(overrides)
    resp = client.post("/sessions", json=payload, headers=_auth(token))
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestAttendanceAuthorization:
    def test_endpoints_require_authentication(self, client):
        assert client.get("/sessions").status_code == 401
        assert client.post("/sessions", json={"group_id": "x"}).status_code == 401
        assert client.post(
            "/attendance", json={"enrollment_id": "e"}
        ).status_code == 401
        assert client.get("/enrollments/e/attendance").status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        assert client.get("/sessions", headers=_auth(token)).status_code == 403
        assert (
            client.get("/enrollments/e/attendance", headers=_auth(token)).status_code
            == 403
        )

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("attendance.view",),
        )
        token = _switch(
            client, _login(client, "viewer2@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post("/sessions", json={"group_id": "g"}, headers=_auth(token))
        assert resp.status_code == 403

    def test_requires_record_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer3@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("attendance.view", "attendance.create"),
        )
        token = _switch(
            client, _login(client, "viewer3@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/attendance",
            json={"enrollment_id": "e", "session_id": "s", "status": "present"},
            headers=_auth(token),
        )
        assert resp.status_code == 403


class TestAttendanceCrud:
    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        return client, token, test_engine

    def test_create_and_list_sessions(self, admin_ctx):
        client, token, engine = admin_ctx
        _seed_group(engine)
        body = _create_session(client, token)
        assert body["school_id"] == SCHOOL_A
        assert body["group_id"] == "grp-a"
        assert body["lesson"] == "Algebra"
        # legacy schema shape preserved: no version exposed
        assert "version" not in body
        resp = client.get("/sessions", headers=_auth(token))
        assert resp.status_code == 200
        assert [s["id"] for s in resp.json()] == [body["id"]]

    def test_create_session_unknown_group_404(self, admin_ctx):
        client, token, _engine = admin_ctx
        resp = client.post(
            "/sessions",
            json={
                "group_id": "nope",
                "starts_at": "2026-08-03T09:00:00",
                "duration_minutes": 60,
            },
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_create_session_foreign_group_404(self, admin_ctx):
        client, token, engine = admin_ctx
        _seed_group(engine, tenant=SCHOOL_B)
        resp = client.post(
            "/sessions",
            json={
                "group_id": "grp-a",
                "starts_at": "2026-08-03T09:00:00",
                "duration_minutes": 60,
            },
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_record_attendance_and_list_by_enrollment(self, admin_ctx):
        client, token, engine = admin_ctx
        _seed_group(engine)
        _seed_enrollment(engine)
        session = _create_session(client, token)
        resp = client.post(
            "/attendance",
            json={
                "enrollment_id": "enr-a",
                "session_id": session["id"],
                "status": "present",
                "notes": "on time",
            },
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        # schema boundary: API serializes lowercase (legacy contract);
        # storage keeps the PG name-token (verified in infra tests)
        assert body["status"] == "present"
        assert body["school_id"] == SCHOOL_A
        assert body["enrollment_id"] == "enr-a"
        list_resp = client.get(
            "/enrollments/enr-a/attendance", headers=_auth(token),
        )
        assert list_resp.status_code == 200
        assert [r["id"] for r in list_resp.json()] == [body["id"]]

    def test_duplicate_attendance_409(self, admin_ctx):
        client, token, engine = admin_ctx
        _seed_group(engine)
        _seed_enrollment(engine)
        session = _create_session(client, token)
        payload = {
            "enrollment_id": "enr-a",
            "session_id": session["id"],
            "status": "present",
        }
        assert (
            client.post("/attendance", json=payload, headers=_auth(token)).status_code
            == 201
        )
        resp = client.post("/attendance", json=payload, headers=_auth(token))
        assert resp.status_code == 409, resp.text

    def test_non_active_enrollment_409(self, admin_ctx):
        client, token, engine = admin_ctx
        _seed_group(engine)
        _seed_enrollment(engine, status="PAUSED")
        session = _create_session(client, token)
        resp = client.post(
            "/attendance",
            json={
                "enrollment_id": "enr-a",
                "session_id": session["id"],
                "status": "present",
            },
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_group_mismatch_422(self, admin_ctx):
        client, token, engine = admin_ctx
        _seed_group(engine, group_id="grp-a")
        _seed_group(engine, group_id="grp-b", code="G-2")
        _seed_enrollment(engine, current_group_id="grp-a")
        session = _create_session(client, token, group_id="grp-b")
        resp = client.post(
            "/attendance",
            json={
                "enrollment_id": "enr-a",
                "session_id": session["id"],
                "status": "present",
            },
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_missing_enrollment_404(self, admin_ctx):
        client, token, engine = admin_ctx
        _seed_group(engine)
        session = _create_session(client, token)
        resp = client.post(
            "/attendance",
            json={
                "enrollment_id": "nope",
                "session_id": session["id"],
                "status": "present",
            },
            headers=_auth(token),
        )
        assert resp.status_code == 404, resp.text

    def test_missing_session_404(self, admin_ctx):
        client, token, engine = admin_ctx
        _seed_group(engine)
        _seed_enrollment(engine)
        resp = client.post(
            "/attendance",
            json={
                "enrollment_id": "enr-a",
                "session_id": "nope",
                "status": "present",
            },
            headers=_auth(token),
        )
        assert resp.status_code == 404, resp.text

    def test_attendance_status_payloads_accepted(self, admin_ctx):
        client, token, engine = admin_ctx
        _seed_group(engine)
        _seed_enrollment(engine)
        session = _create_session(client, token)
        for status in ("present", "late", "absent", "excused"):
            resp = client.post(
                "/attendance",
                json={
                    "enrollment_id": "enr-a",
                    "session_id": session["id"],
                    "status": status,
                    "notes": "n",
                },
                headers=_auth(token),
            )
            assert resp.status_code == 201, (status, resp.text)
            # unique per (enrollment, session) → only the first may succeed;
            # subsequent records need a fresh session
            session = _create_session(client, token)


class TestAttendanceTenantIsolation:
    @pytest.fixture
    def two_tenants(self, client, test_engine):
        _provision_user(
            test_engine, "admin-a@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        _provision_user(
            test_engine, "admin-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_a = _switch(
            client, _login(client, "admin-a@example.com", "password1"), SCHOOL_A,
        )
        token_b = _switch(
            client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B,
        )
        return client, token_a, token_b, test_engine

    def test_list_sessions_scoped(self, two_tenants):
        client, token_a, token_b, engine = two_tenants
        _seed_group(engine, tenant=SCHOOL_A)
        _seed_group(engine, group_id="grp-b", code="G-2", tenant=SCHOOL_B)
        _create_session(client, token_a)
        _create_session(client, token_b, group_id="grp-b")
        list_a = client.get("/sessions", headers=_auth(token_a)).json()
        list_b = client.get("/sessions", headers=_auth(token_b)).json()
        assert len(list_a) == 1 and len(list_b) == 1

    def test_cross_tenant_enrollment_probe_403(self, two_tenants):
        """ID-008A F4 ownership probe on the enrollment path parameter:
        cross-tenant → 403 (never 404)."""
        client, _token_a, token_b, engine = two_tenants
        _seed_group(engine)
        _seed_enrollment(engine, tenant=SCHOOL_A)
        resp = client.get(
            "/enrollments/enr-a/attendance", headers=_auth(token_b),
        )
        assert resp.status_code == 403, resp.text

    def test_missing_enrollment_probe_404(self, two_tenants):
        client, token_a, _token_b, _engine = two_tenants
        resp = client.get(
            "/enrollments/nope/attendance", headers=_auth(token_a),
        )
        assert resp.status_code == 404, resp.text

    def test_cross_tenant_session_list_invisible(self, two_tenants):
        client, token_a, token_b, engine = two_tenants
        _seed_group(engine, tenant=SCHOOL_A)
        _create_session(client, token_a)
        assert client.get("/sessions", headers=_auth(token_b)).json() == []