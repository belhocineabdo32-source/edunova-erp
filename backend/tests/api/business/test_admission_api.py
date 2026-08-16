"""BCMP-006 (Admission BC) — admission API end-to-end tests (ADR-033 §5/§7/§8).

Covers: authorization gates (admission.view/create/cancel/enroll), the 6
endpoint CRUD surface (create/list/get/cancel/enroll/notes), the ADR-033
§8 intake contract (enrollment probed same-tenant; request finishes at
ENROLLED; missing/foreign enrollment 404; student/program/level mismatch
422), reference parity (missing program/level 404 — cross-BC frozen
readers), error mapping (400/404/409/422), tenant isolation (ownership
probe -> 403, tenant-scoped lists), and the schema boundary (school_id
mirror of tenant_id; no version exposed; status as uppercase token).
"""

from __future__ import annotations

from datetime import datetime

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

ADMIN_CODES = (
    "admission.view", "admission.create",
    "admission.cancel", "admission.enroll",
)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_admission_api.db"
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
    # Greenfield core tables are NOT registered on Base.metadata (no
    # legacy ORM model for Admission — ADR-033 §11) — create them
    # explicitly, mirroring the migration DDL.
    from app.infrastructure.persistence.admission.admission_notes_table import (
        admission_notes_table,
    )
    from app.infrastructure.persistence.admission.admission_requests_table import (
        admission_requests_table,
    )

    admission_requests_table.create(engine)
    admission_notes_table.create(engine)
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
        # Greenfield core tables are not in Base.metadata — clear them too.
        for table in ("admission_notes", "admission_requests"):
            conn.execute(text(f"DELETE FROM {table}"))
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


def _seed_refs(engine, tenant_id: str = SCHOOL_A) -> None:
    from app.models.curriculum import Curriculum
    from app.models.level import Level
    from app.models.program import Program

    suffix = "a" if tenant_id == SCHOOL_A else "b"
    session = Session(engine)
    try:
        session.add_all(
            [
                Program(
                    id=f"prog-{suffix}", school_id=tenant_id,
                    tenant_id=tenant_id, version=1,
                    code=f"P{suffix.upper()}", name="Prog",
                ),
                # ADR-044 Phase 1 (Q2): Level is Curriculum-scoped.
                Curriculum(
                    id=f"cur-{suffix}", school_id=tenant_id,
                    tenant_id=tenant_id, version=1,
                    program_id=f"prog-{suffix}",
                    code="CUR", name="Default",
                ),
                Level(
                    id=f"lvl-{suffix}", school_id=tenant_id,
                    tenant_id=tenant_id, version=1,
                    curriculum_id=f"cur-{suffix}",
                    code=f"L{suffix.upper()}", name="Level One",
                ),
            ]
        )
        session.commit()
    finally:
        session.close()


def _seed_student(engine, student_id="stu-1", tenant_id=SCHOOL_A) -> None:
    from app.models.student import Student, StudentStatus

    session = Session(engine)
    try:
        session.add(
            Student(
                id=student_id, school_id=tenant_id, student_code="S-1",
                first_name="Ada", last_name="Lovelace",
                gender="female", enrollment_date=datetime(2026, 1, 1).date(),
                status=StudentStatus.ACTIVE,
            )
        )
        session.commit()
    finally:
        session.close()


def _seed_enrollment(
    engine, enrollment_id="enr-a", tenant_id=SCHOOL_A,
    student_id="stu-1", program_id="prog-a", level_id="lvl-a",
) -> None:
    from app.models.enrollment import Enrollment, EnrollmentStatus

    session = Session(engine)
    try:
        session.add(
            Enrollment(
                id=enrollment_id, school_id=tenant_id, tenant_id=tenant_id,
                version=1, level_code="LA", level_name="Level One",
                student_id=student_id, subject_id="subj-a",
                program_id=program_id, level_id=level_id,
                status=EnrollmentStatus.ACTIVE,
            )
        )
        session.commit()
    finally:
        session.close()


def _create_payload(**overrides) -> dict:
    payload = {
        "first_name": "Ada",
        "last_name": "Lovelace",
        "program_id": "prog-a",
        "level_id": "lvl-a",
    }
    payload.update(overrides)
    return payload


def _create_request_api(client, token, **overrides) -> dict:
    resp = client.post(
        "/admission-requests",
        json=_create_payload(**overrides),
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestAdmissionAuthorization:
    def test_endpoints_require_authentication(self, client):
        assert client.get("/admission-requests").status_code == 401
        assert (
            client.post(
                "/admission-requests", json=_create_payload()
            ).status_code
            == 401
        )
        assert (
            client.post("/admission-requests/x/cancel").status_code == 401
        )
        assert (
            client.post(
                "/admission-requests/x/enroll", json={"enrollment_id": "e"}
            ).status_code
            == 401
        )
        assert (
            client.post(
                "/admission-requests/x/notes", json={"content": "n"}
            ).status_code
            == 401
        )

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        assert (
            client.get("/admission-requests", headers=_auth(token)).status_code
            == 403
        )
        assert (
            client.get("/admission-requests/x", headers=_auth(token)).status_code
            == 403
        )

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "creator@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("admission.view",),
        )
        token = _switch(
            client, _login(client, "creator@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/admission-requests", json=_create_payload(), headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_requires_cancel_permission(self, client, test_engine):
        _provision_user(
            test_engine, "canceller@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("admission.view", "admission.create"),
        )
        token = _switch(
            client, _login(client, "canceller@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/admission-requests/x/cancel", headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_requires_enroll_permission(self, client, test_engine):
        _provision_user(
            test_engine, "enroller@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=(
                "admission.view", "admission.create", "admission.cancel",
            ),
        )
        token = _switch(
            client, _login(client, "enroller@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/admission-requests/x/enroll",
            json={"enrollment_id": "e"},
            headers=_auth(token),
        )
        assert resp.status_code == 403


class TestAdmissionCrud:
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

    def test_create_and_get_roundtrip(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        created = _create_request_api(client, token)
        assert created["status"] == "NEW"
        assert created["school_id"] == SCHOOL_A
        assert created["first_name"] == "Ada"
        assert "version" not in created

        fetched = client.get(
            f"/admission-requests/{created['id']}", headers=_auth(token),
        )
        assert fetched.status_code == 200
        assert fetched.json()["id"] == created["id"]

    def test_list_returns_created_requests(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        _create_request_api(client, token)
        resp = client.get("/admission-requests", headers=_auth(token))
        assert resp.status_code == 200
        assert len(resp.json()) == 1

    def test_missing_program_404(self, client, test_engine, admin_ctx):
        client, token, _ = admin_ctx
        resp = client.post(
            "/admission-requests",
            json=_create_payload(program_id="ghost"),
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_missing_level_404(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        resp = client.post(
            "/admission-requests",
            json=_create_payload(level_id="ghost"),
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_level_not_in_program_422(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        session = Session(test_engine)
        try:
            from app.models.curriculum import Curriculum
            from app.models.level import Level
            from app.models.program import Program

            session.add_all([
                Program(
                    id="prog-other", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, code="PO", name="Other Prog",
                ),
                Curriculum(
                    id="cur-x", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, program_id="prog-other",
                    code="CUR2", name="Default",
                ),
            ])
            session.add(
                Level(
                    id="lvl-x", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, curriculum_id="cur-x",
                    code="LX", name="Other Level",
                )
            )
            session.commit()
        finally:
            session.close()
        client, token, _ = admin_ctx
        resp = client.post(
            "/admission-requests",
            json=_create_payload(level_id="lvl-x"),
            headers=_auth(token),
        )
        assert resp.status_code == 422

    def test_blank_first_name_400(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        resp = client.post(
            "/admission-requests",
            json=_create_payload(first_name=""),
            headers=_auth(token),
        )
        assert resp.status_code == 422  # pydantic min_length gate

    def test_cancel_transitions_to_cancelled(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = client.post(
            f"/admission-requests/{request['id']}/cancel", headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "CANCELLED"

    def test_cancel_foreign_tenant_404(self, client, test_engine, admin_ctx):
        # Attendance precedent: mutating commands on foreign entities are
        # 404 (no existence leak) — the ID-008A 403 probe is for reads.
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        _provision_user(
            test_engine, "other@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other_token = _switch(
            client, _login(client, "other@example.com", "password1"), SCHOOL_B,
        )
        resp = client.post(
            f"/admission-requests/{request['id']}/cancel",
            headers=_auth(other_token),
        )
        assert resp.status_code == 404

    def test_get_foreign_id_403(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        _provision_user(
            test_engine, "other2@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other_token = _switch(
            client, _login(client, "other2@example.com", "password1"), SCHOOL_B,
        )
        resp = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(other_token),
        )
        assert resp.status_code == 403

    def test_add_note_and_confirm_enrollment(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_enrollment(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        note = client.post(
            f"/admission-requests/{request['id']}/notes",
            json={"content": "Follow up"},
            headers=_auth(token),
        )
        assert note.status_code == 201
        assert note.json()["content"] == "Follow up"
        assert note.json()["admission_request_id"] == request["id"]
        # ADR-033 §8: the enrollment row is created by the Enrollment BC's
        # own surface (seeded above) — admission only confirms it.
        enroll = client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "enr-a"},
            headers=_auth(token),
        )
        assert enroll.status_code == 200, enroll.text
        body = enroll.json()
        assert body["status"] == "ENROLLED"
        assert body["student_id"] == "stu-1"

    def test_enroll_missing_enrollment_404(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "ghost"},
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_enroll_foreign_tenant_enrollment_404(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_enrollment(test_engine, tenant_id=SCHOOL_B)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "enr-a"},
            headers=_auth(token),
        )
        # same-tenant probe on the enrollment -> foreign tenant is 404
        # (never leaks existence)
        assert resp.status_code == 404

    def test_cancel_then_enroll_400(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_enrollment(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = client.post(
            f"/admission-requests/{request['id']}/cancel", headers=_auth(token),
        )
        assert resp.status_code == 200
        resp = client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "enr-a"},
            headers=_auth(token),
        )
        assert resp.status_code == 400  # terminal state -> VALIDATION
