"""BCMP-009 (Subjects BC) — subjects API end-to-end tests (ADR-036 §4/§5/§6/§10).

Covers: authorization gates (subjects.view/create/update — NO
subjects.delete permission; the DELETE verb is not routed -> 405), the
4-endpoint surface (list/get/create/update), the code/name uniqueness
invariants (409), the deactivate-guard (referenced subject cannot be
deactivated -> 409; delete is replaced by guarded deactivation, ADR-036
R-1), reactivation, tenant isolation (ownership probe -> 403), the
schema boundary (school_id mirror; no version exposed; extra fields ->
422).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from tests.api.business.test_groups_api import (
    _login,
    _provision_user,
    _switch,
)

SCHOOL_A = "tenant-a"
SCHOOL_B = "tenant-b"

ADMIN_CODES = ("subjects.view", "subjects.create", "subjects.update")

VIEWER_CODES = ("subjects.view",)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_subjects_api.db"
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


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _seed_enrollment(engine, enrollment_id="enr-a",
                     tenant_id=SCHOOL_A, subject_id="subj-a") -> None:
    from app.models.enrollment import Enrollment, EnrollmentStatus

    session = Session(engine)
    try:
        session.add(
            Enrollment(
                id=enrollment_id, school_id=tenant_id,
                tenant_id=tenant_id, version=1,
                student_id="stu-1", subject_id=subject_id,
                program_id="prog-1", level_id="lvl-1",
                status=EnrollmentStatus.ACTIVE,
                level_code="L1", level_name="Level One",
            )
        )
        session.commit()
    finally:
        session.close()


def _seed_terminal_enrollment(engine, enrollment_id="enr-t",
                              tenant_id=SCHOOL_A, subject_id="subj-a") -> None:
    from app.models.enrollment import Enrollment, EnrollmentStatus

    session = Session(engine)
    try:
        session.add(
            Enrollment(
                id=enrollment_id, school_id=tenant_id,
                tenant_id=tenant_id, version=1,
                student_id="stu-1", subject_id=subject_id,
                program_id="prog-1", level_id="lvl-1",
                status=EnrollmentStatus.COMPLETED,
                level_code="L1", level_name="Level One",
            )
        )
        session.commit()
    finally:
        session.close()


def _seed_group(engine, group_id="grp-a", tenant_id=SCHOOL_A,
                subject_id="subj-a") -> None:
    from app.models.group import Group, GroupStatus

    session = Session(engine)
    try:
        session.add(
            Group(
                id=group_id, school_id=tenant_id, tenant_id=tenant_id,
                version=1, code="G-1", name="Alpha",
                subject_id=subject_id, program_id="prog-1", level_id="lvl-1",
                min_capacity=1, max_capacity=10,
                status=GroupStatus.PLANNING,
            )
        )
        session.commit()
    finally:
        session.close()


@pytest.fixture
def admin_ctx(client, test_engine):
    _provision_user(
        test_engine, "admin@example.com", "password1",
        tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
    )
    token = _switch(
        client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
    )
    return client, token, test_engine


def _create_payload(**overrides) -> dict:
    payload = {
        "code": "MATH",
        "name": "Mathematics",
        "description": "Algebra & geometry",
        "display_order": 1,
        "color": "#ff0000",
        "icon": "math-icon",
    }
    payload.update(overrides)
    return payload


def _create_subject_api(client, token, **overrides) -> dict:
    resp = client.post(
        "/subjects",
        json=_create_payload(**overrides),
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestAuthorization:
    def test_subjects_require_authentication(self, client) -> None:
        resp = client.get("/subjects")
        assert resp.status_code == 401, resp.text

    def test_list_requires_view_permission(self, client, test_engine) -> None:
        _provision_user(
            test_engine, "nosubject@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("attendance.view",),
        )
        token = _switch(
            client,
            _login(client, "nosubject@example.com", "password1"),
            SCHOOL_A,
        )
        resp = client.get("/subjects", headers=_auth(token))
        assert resp.status_code == 403, resp.text

    def test_create_requires_create_permission(
        self, client, test_engine
    ) -> None:
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=VIEWER_CODES,
        )
        token = _switch(
            client,
            _login(client, "viewer@example.com", "password1"),
            SCHOOL_A,
        )
        resp = client.post(
            "/subjects", json=_create_payload(), headers=_auth(token)
        )
        assert resp.status_code == 403, resp.text

    def test_update_requires_update_permission(
        self, client, test_engine, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        body = _create_subject_api(client, token)
        _provision_user(
            test_engine, "viewer2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=VIEWER_CODES,
        )
        viewer = _switch(
            client,
            _login(client, "viewer2@example.com", "password1"),
            SCHOOL_A,
        )
        resp = client.put(
            f"/subjects/{body['id']}",
            json={"name": "Renamed"},
            headers=_auth(viewer),
        )
        assert resp.status_code == 403, resp.text

    def test_delete_is_not_routed(self, client, test_engine,
                                  admin_ctx) -> None:
        client, token, engine = admin_ctx
        body = _create_subject_api(client, token)
        resp = client.delete(
            f"/subjects/{body['id']}", headers=_auth(token)
        )
        # ADR-036 R-1: NO DELETE endpoint — deactivation replaces delete.
        assert resp.status_code == 405, resp.text


class TestCreateSubject:
    def test_happy_path(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_subject_api(client, token)
        assert body["code"] == "MATH"
        assert body["name"] == "Mathematics"
        assert body["description"] == "Algebra & geometry"
        assert body["school_id"] == SCHOOL_A
        assert body["is_active"] is True
        assert "version" not in body  # ConcurrencyToken never exposed
        assert "tenant_id" not in body  # tenant is ambient (ADR-027)
        assert "token" not in body  # canonical token is system-managed (RATIFIED 2026-08-19)

    def test_create_cannot_set_canonical_token(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        # The canonical Subject token is system-level — a client payload
        # containing `token` is rejected (extra='forbid'), never accepted.
        resp = client.post(
            "/subjects", json=_create_payload(token="EN"),
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_duplicate_code_is_conflict(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _create_subject_api(client, token)
        resp = client.post(
            "/subjects",
            json=_create_payload(code="MATH", name="Other"),
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_duplicate_name_is_conflict(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _create_subject_api(client, token)
        resp = client.post(
            "/subjects",
            json=_create_payload(code="PHY", name="Mathematics"),
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_extra_field_is_rejected(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.post(
            "/subjects",
            json=_create_payload(course="unratified-vocabulary"),
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_missing_code_is_rejected(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        payload = _create_payload()
        del payload["code"]
        resp = client.post(
            "/subjects", json=payload, headers=_auth(token)
        )
        assert resp.status_code == 422, resp.text


class TestListAndGet:
    def test_list_is_tenant_scoped(self, client, test_engine,
                                   admin_ctx) -> None:
        client, token, engine = admin_ctx
        _create_subject_api(client, token, code="MATH", name="Mathematics")
        _create_subject_api(client, token, code="PHY", name="Physics")
        # Another tenant's subjects must not leak.
        _provision_user(
            test_engine, "adminb@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_b = _switch(
            client,
            _login(client, "adminb@example.com", "password1"),
            SCHOOL_B,
        )
        _create_subject_api(client, token_b, code="CHEM", name="Chemistry")
        codes = {
            s["code"]
            for s in client.get(
                "/subjects", headers=_auth(token)
            ).json()
        }
        assert codes == {"MATH", "PHY"}

    def test_get_by_id_happy_path(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_subject_api(client, token)
        resp = client.get(f"/subjects/{body['id']}", headers=_auth(token))
        assert resp.status_code == 200, resp.text
        assert resp.json()["code"] == "MATH"

    def test_get_missing_is_not_found(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.get("/subjects/nope", headers=_auth(token))
        assert resp.status_code == 404, resp.text

    def test_cross_tenant_get_is_forbidden(self, client, test_engine,
                                           admin_ctx) -> None:
        client, token, engine = admin_ctx
        body = _create_subject_api(client, token)
        _provision_user(
            test_engine, "adminb2@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_b = _switch(
            client,
            _login(client, "adminb2@example.com", "password1"),
            SCHOOL_B,
        )
        resp = client.get(
            f"/subjects/{body['id']}", headers=_auth(token_b)
        )
        # ID-008A ownership probe: cross-tenant -> 403, never 404/data.
        assert resp.status_code == 403, resp.text


class TestUpdateSubject:
    def test_field_update(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_subject_api(client, token)
        resp = client.put(
            f"/subjects/{body['id']}",
            json={"name": "Applied Mathematics", "display_order": 5},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        updated = resp.json()
        assert updated["name"] == "Applied Mathematics"
        assert updated["display_order"] == 5
        assert updated["is_active"] is True

    def test_update_duplicate_code_is_conflict(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _create_subject_api(client, token, code="MATH", name="Mathematics")
        other = _create_subject_api(client, token, code="PHY",
                                    name="Physics")
        resp = client.put(
            f"/subjects/{other['id']}",
            json={"code": "MATH"},
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_update_cannot_change_canonical_token(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_subject_api(client, token)
        resp = client.put(
            f"/subjects/{body['id']}",
            json={"token": "EN"},
            headers=_auth(token),
        )
        # token is not an editable Subject setting — rejected (extra='forbid').
        assert resp.status_code == 422, resp.text

    def test_update_missing_is_not_found(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.put(
            "/subjects/nope", json={"name": "X"}, headers=_auth(token)
        )
        assert resp.status_code == 404, resp.text

    def test_cross_tenant_update_is_forbidden(self, client, test_engine,
                                              admin_ctx) -> None:
        client, token, engine = admin_ctx
        body = _create_subject_api(client, token)
        _provision_user(
            test_engine, "adminb3@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_b = _switch(
            client,
            _login(client, "adminb3@example.com", "password1"),
            SCHOOL_B,
        )
        resp = client.put(
            f"/subjects/{body['id']}",
            json={"name": "X"},
            headers=_auth(token_b),
        )
        assert resp.status_code == 403, resp.text


class TestDeactivateLifecycle:
    def test_deactivate_happy_path(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_subject_api(client, token)
        resp = client.put(
            f"/subjects/{body['id']}",
            json={"is_active": False},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["is_active"] is False

    def test_deactivate_guarded_when_referenced_by_enrollment(
        self, client, test_engine, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        body = _create_subject_api(client, token)
        _seed_enrollment(engine, subject_id=body["id"])
        resp = client.put(
            f"/subjects/{body['id']}",
            json={"is_active": False},
            headers=_auth(token),
        )
        # ADR-036 R-3 deactivate-guard: live enrollment reference -> 409.
        assert resp.status_code == 409, resp.text
        # App-wide convention: the identity http_exception_handler
        # restyles bodies to {"code", "message"} (no FastAPI "detail").
        assert "referenced" in resp.json()["message"]
        # The subject is still active — the guard did not half-apply.
        get = client.get(f"/subjects/{body['id']}", headers=_auth(token))
        assert get.json()["is_active"] is True

    def test_deactivate_guarded_when_referenced_by_group(
        self, client, test_engine, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        body = _create_subject_api(client, token)
        _seed_group(engine, subject_id=body["id"])
        resp = client.put(
            f"/subjects/{body['id']}",
            json={"is_active": False},
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_terminal_enrollment_does_not_block_deactivate(
        self, client, test_engine, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        body = _create_subject_api(client, token)
        _seed_terminal_enrollment(engine, subject_id=body["id"])
        resp = client.put(
            f"/subjects/{body['id']}",
            json={"is_active": False},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["is_active"] is False

    def test_reactivate_restores(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_subject_api(client, token)
        client.put(
            f"/subjects/{body['id']}",
            json={"is_active": False},
            headers=_auth(token),
        )
        resp = client.put(
            f"/subjects/{body['id']}",
            json={"is_active": True},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["is_active"] is True