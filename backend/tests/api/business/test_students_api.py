"""BCMP-010 (Students BC) — students API end-to-end tests (ADR-037 §4/§5/§6/§10).

Covers: authorization gates (students.view/create/update — NO
``students.delete`` permission; the DELETE verb is not routed -> 405),
the 4-endpoint surface (list/get/create/update), the student_code
uniqueness invariant (409 — R-2), the deactivate-guard (a student
referenced by a non-terminal enrollment, any admission request, or any
assessment roster row cannot be deactivated -> 409; delete is replaced
by guarded deactivation, ADR-037 R-1/R-3), the ACTIVE <-> INACTIVE
lifecycle (inactive->inactive transitions -> 400 — no status machine,
ADR-037 §5), reactivation, tenant isolation (ownership probe -> 403),
and the schema boundary (school_id mirror; no version exposed; extra
fields -> 422; status/gender PG name-tokens verbatim — R-8).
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

ADMIN_CODES = ("students.view", "students.create", "students.update")
VIEWER_CODES = ("students.view",)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_students_api.db"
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
    # The legacy ORM ``students`` table exists WITHOUT the additive
    # columns (the frozen ORM model is untouched by BCMP-010); apply
    # the additive migration shape (ADR-037 §8 — R-5/R-2) exactly as
    # the live migration e4f8a1b2c9d6 does.
    with engine.begin() as conn:
        conn.execute(
            text("ALTER TABLE students ADD COLUMN tenant_id VARCHAR(36)")
        )
        conn.execute(
            text("ALTER TABLE students ADD COLUMN version INTEGER DEFAULT 1")
        )
        # Backfill school_id -> tenant_id (ADR-027 mirror).
        conn.execute(
            text("UPDATE students SET tenant_id = school_id "
                 "WHERE tenant_id IS NULL")
        )
        conn.execute(
            text("UPDATE students SET version = 1 WHERE version IS NULL")
        )
        conn.execute(
            text(
                "CREATE UNIQUE INDEX uq_students_school_id_student_code "
                "ON students (school_id, student_code)"
            )
        )
        conn.execute(
            text("CREATE INDEX ix_students_tenant_id ON students (tenant_id)")
        )
    # Greenfield core consumer tables (not in Base.metadata — the
    # certified stacks have no ORM models; ADR-033/034) for the
    # deactivate-guard probe (R-3).
    from app.infrastructure.persistence.admission.admission_requests_table import (
        admission_requests_table,
    )
    from app.infrastructure.persistence.assessment.assessment_tables import (
        assessment_results_table,
    )

    admission_requests_table.create(engine)
    assessment_results_table.create(engine)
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
        for table in ("admission_requests", "assessment_results"):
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


def _seed_enrollment(engine, enrollment_id="enr-a",
                     tenant_id=SCHOOL_A, student_id="stu-x") -> None:
    from app.models.enrollment import Enrollment, EnrollmentStatus

    session = Session(engine)
    try:
        session.add(
            Enrollment(
                id=enrollment_id, school_id=tenant_id,
                tenant_id=tenant_id, version=1,
                student_id=student_id, subject_id="subj-1",
                program_id="prog-1", level_id="lvl-1",
                status=EnrollmentStatus.ACTIVE,
                level_code="L1", level_name="Level One",
            )
        )
        session.commit()
    finally:
        session.close()


def _seed_terminal_enrollment(engine, enrollment_id="enr-t",
                              tenant_id=SCHOOL_A, student_id="stu-x") -> None:
    from app.models.enrollment import Enrollment, EnrollmentStatus

    session = Session(engine)
    try:
        session.add(
            Enrollment(
                id=enrollment_id, school_id=tenant_id,
                tenant_id=tenant_id, version=1,
                student_id=student_id, subject_id="subj-1",
                program_id="prog-1", level_id="lvl-1",
                status=EnrollmentStatus.COMPLETED,
                level_code="L1", level_name="Level One",
            )
        )
        session.commit()
    finally:
        session.close()


def _seed_admission_request(engine, student_id="stu-x",
                            tenant_id=SCHOOL_A) -> None:
    session = Session(engine)
    try:
        session.execute(
            text(
                "INSERT INTO admission_requests (id, tenant_id, "
                "first_name, last_name, program_id, level_id, "
                "student_id, status, version, created_at, updated_at) "
                "VALUES ('adm-1', :tenant, 'F', 'L', 'prog-1', 'lvl-1', "
                ":sid, 'NEW', 1, '2026-01-01', '2026-01-01')"
            ),
            {"tenant": tenant_id, "sid": student_id},
        )
        session.commit()
    finally:
        session.close()


def _seed_assessment_result(engine, student_id="stu-x",
                            tenant_id=SCHOOL_A) -> None:
    session = Session(engine)
    try:
        session.execute(
            text(
                "INSERT INTO assessment_results (id, tenant_id, "
                "assessment_id, student_id) VALUES ('res-1', :tenant, "
                "'asm-1', :sid)"
            ),
            {"tenant": tenant_id, "sid": student_id},
        )
        session.commit()
    finally:
        session.close()


@pytest.fixture
def admin_ctx(client, test_engine):
    _provision_user(
        test_engine, "admin@example.com", "password123",
        tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
    )
    token = _switch(
        client,
        _login(client, "admin@example.com", "password123"),
        SCHOOL_A,
    )
    return client, token, test_engine


def _create_payload(**overrides) -> dict:
    payload = {
        "student_code": "STU-0001",
        "first_name": "Ada",
        "last_name": "Lovelace",
        "gender": "FEMALE",
        "birth_date": "1815-12-10",
        "email": "ada@example.com",
        "phone": "+1-555",
        "address": "12 Analytical Way",
        "guardian_name": "Mary",
        "guardian_phone": "+2-555",
    }
    payload.update(overrides)
    return payload


def _create_student_api(client, token, **overrides) -> dict:
    resp = client.post(
        "/students",
        json=_create_payload(**overrides),
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestAuthorization:
    def test_students_require_authentication(self, client) -> None:
        resp = client.get("/students")
        assert resp.status_code == 401, resp.text

    def test_list_requires_view_permission(self, client, test_engine) -> None:
        _provision_user(
            test_engine, "noview@example.com", "password123",
            tenant_id=SCHOOL_A,
            permission_codes=("attendance.view",),
        )
        token = _switch(
            client,
            _login(client, "noview@example.com", "password123"),
            SCHOOL_A,
        )
        resp = client.get("/students", headers=_auth(token))
        assert resp.status_code == 403

    def test_create_requires_create_permission(self, client, test_engine) -> None:
        _provision_user(
            test_engine, "viewonly@example.com", "password123",
            tenant_id=SCHOOL_A, permission_codes=VIEWER_CODES,
        )
        token = _switch(
            client,
            _login(client, "viewonly@example.com", "password123"),
            SCHOOL_A,
        )
        resp = client.post(
            "/students",
            json=_create_payload(),
            headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_update_requires_update_permission(self, client, admin_ctx) -> None:
        client, token, engine = admin_ctx
        student = _create_student_api(client, token)
        _provision_user(
            engine, "viewonly2@example.com", "password123",
            tenant_id=SCHOOL_A, permission_codes=VIEWER_CODES,
        )
        viewer = _switch(
            client,
            _login(client, "viewonly2@example.com", "password123"),
            SCHOOL_A,
        )
        resp = client.put(
            f"/students/{student['id']}",
            json={"first_name": "Changed"},
            headers=_auth(viewer),
        )
        assert resp.status_code == 403

    def test_delete_is_not_routed(self, client, admin_ctx) -> None:
        client, token, _ = admin_ctx
        student = _create_student_api(client, token)
        resp = client.delete(
            f"/students/{student['id']}", headers=_auth(token)
        )
        assert resp.status_code == 405

    def test_no_delete_permission_code_in_seed(self) -> None:
        import scripts.seed_identity_roles as seed_mod

        code = "students.delete"
        assert all(
            code not in role.get("permissions", [])
            for role in seed_mod.BASELINE_ROLES
        )


class TestCrud:
    def test_create_happy_path(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_student_api(client, token)
        assert body["student_code"] == "STU-0001"
        assert body["first_name"] == "Ada"
        assert body["gender"] == "FEMALE"
        assert body["status"] == "ACTIVE"
        assert body["school_id"] == SCHOOL_A
        assert "version" not in body

    def test_get_by_id(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        created = _create_student_api(client, token)
        resp = client.get(
            f"/students/{created['id']}", headers=_auth(token)
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["id"] == created["id"]
        assert body["school_id"] == SCHOOL_A
        assert "tenant_id" not in body
        assert "version" not in body

    def test_list_and_get(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _create_student_api(client, token, student_code="STU-0001")
        _create_student_api(client, token, student_code="STU-0002")
        resp = client.get("/students", headers=_auth(token))
        assert resp.status_code == 200
        codes = {s["student_code"] for s in resp.json()}
        assert codes == {"STU-0001", "STU-0002"}

    def test_update_fields(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        student = _create_student_api(client, token)
        resp = client.put(
            f"/students/{student['id']}",
            json={"first_name": "Augusta", "guardian_phone": "+9-999"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["first_name"] == "Augusta"
        assert body["guardian_phone"] == "+9-999"
        assert body["status"] == "ACTIVE"

    def test_unknown_field_is_422(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.post(
            "/students",
            json=_create_payload(no_such_field="x"),
            headers=_auth(token),
        )
        assert resp.status_code == 422

    def test_duplicate_student_code_is_409(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _create_student_api(client, token)
        resp = client.post(
            "/students",
            json=_create_payload(),
            headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_missing_student_get_is_404(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.get("/students/missing-id", headers=_auth(token))
        assert resp.status_code == 404


class TestTenantIsolation:
    def test_cross_tenant_get_is_403(self, client, admin_ctx, test_engine) -> None:
        _, token, _ = admin_ctx
        student = _create_student_api(client, token)
        _provision_user(
            test_engine, "other@example.com", "password123",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other = _switch(
            client,
            _login(client, "other@example.com", "password123"),
            SCHOOL_B,
        )
        resp = client.get(
            f"/students/{student['id']}", headers=_auth(other)
        )
        assert resp.status_code == 403

    def test_cross_tenant_update_is_403(self, client, admin_ctx, test_engine) -> None:
        _, token, _ = admin_ctx
        student = _create_student_api(client, token)
        _provision_user(
            test_engine, "other2@example.com", "password123",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other = _switch(
            client,
            _login(client, "other2@example.com", "password123"),
            SCHOOL_B,
        )
        resp = client.put(
            f"/students/{student['id']}",
            json={"first_name": "Hijack"},
            headers=_auth(other),
        )
        assert resp.status_code == 403


class TestDeactivateGuard:
    def test_deactivate_happy_path(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        student = _create_student_api(client, token)
        resp = client.put(
            f"/students/{student['id']}",
            json={"status": "SUSPENDED"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "SUSPENDED"

    def test_reactivate(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        student = _create_student_api(client, token)
        client.put(
            f"/students/{student['id']}",
            json={"status": "SUSPENDED"},
            headers=_auth(token),
        )
        resp = client.put(
            f"/students/{student['id']}",
            json={"status": "ACTIVE"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "ACTIVE"

    def test_inactive_to_inactive_is_400(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        student = _create_student_api(client, token)
        client.put(
            f"/students/{student['id']}",
            json={"status": "SUSPENDED"},
            headers=_auth(token),
        )
        resp = client.put(
            f"/students/{student['id']}",
            json={"status": "TRANSFERRED"},
            headers=_auth(token),
        )
        assert resp.status_code == 400

    def test_deactivate_guarded_by_non_terminal_enrollment(
        self, admin_ctx, test_engine
    ) -> None:
        client, token, _ = admin_ctx
        student = _create_student_api(client, token)
        _seed_enrollment(test_engine, student_id=student["id"])
        resp = client.put(
            f"/students/{student['id']}",
            json={"status": "SUSPENDED"},
            headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_deactivate_allowed_with_terminal_enrollment(
        self, admin_ctx, test_engine
    ) -> None:
        client, token, _ = admin_ctx
        student = _create_student_api(client, token)
        _seed_terminal_enrollment(test_engine, student_id=student["id"])
        resp = client.put(
            f"/students/{student['id']}",
            json={"status": "GRADUATED"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "GRADUATED"

    def test_deactivate_guarded_by_admission_request(
        self, admin_ctx, test_engine
    ) -> None:
        client, token, _ = admin_ctx
        student = _create_student_api(client, token)
        _seed_admission_request(test_engine, student_id=student["id"])
        resp = client.put(
            f"/students/{student['id']}",
            json={"status": "SUSPENDED"},
            headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_deactivate_guarded_by_assessment_roster(
        self, admin_ctx, test_engine
    ) -> None:
        client, token, _ = admin_ctx
        student = _create_student_api(client, token)
        _seed_assessment_result(test_engine, student_id=student["id"])
        resp = client.put(
            f"/students/{student['id']}",
            json={"status": "SUSPENDED"},
            headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_other_tenant_references_do_not_guard(
        self, client, admin_ctx, test_engine
    ) -> None:
        client, token, _ = admin_ctx
        student = _create_student_api(client, token)
        _seed_enrollment(test_engine, tenant_id=SCHOOL_B,
                         student_id=student["id"])
        resp = client.put(
            f"/students/{student['id']}",
            json={"status": "SUSPENDED"},
            headers=_auth(token),
        )
        assert resp.status_code == 200