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

CAP-01 (server-side student search) adds ``TestServerSideSearch``: the
``?q=`` contains-match over the seven authorized columns, tenant isolation
of the search, SQL-level ``LIMIT``/``OFFSET``, and — per the task's test
quality bar — statement-level proof that filtering and pagination are
delegated to the database rather than performed in Python.
"""

from __future__ import annotations

import re
from contextlib import contextmanager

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
        # GO — EXECUTE — Arabic Name Fields (2026-08-20): emulate migration
        # d4e5f6a7b8c9 (independent, NULLABLE Arabic identity columns).
        conn.execute(
            text("ALTER TABLE students ADD COLUMN first_name_ar VARCHAR(100)")
        )
        conn.execute(
            text("ALTER TABLE students ADD COLUMN last_name_ar VARCHAR(100)")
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
        # RATIFIED identifier system: canonical STU-YYYY-NNNNNN is always
        # system-generated; the provided code is preserved separately.
        assert re.fullmatch(r"STU-\d{4}-\d{6}", body["student_code"]) is not None
        assert body["legacy_source_code"] == "STU-0001"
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
        _create_student_api(client, token)
        _create_student_api(client, token)
        resp = client.get("/students", headers=_auth(token))
        assert resp.status_code == 200
        students = resp.json()
        codes = {s["student_code"] for s in students}
        # Both students get distinct system-generated references.
        assert len(codes) == 2
        assert all(
            re.fullmatch(r"STU-\d{4}-\d{6}", c) is not None for c in codes
        )
        # The provided code is preserved as the historical/source code.
        assert {s["legacy_source_code"] for s in students} == {"STU-0001"}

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

    def test_manual_student_code_never_overrides_generation(self, admin_ctx) -> None:
        """RATIFIED identifier system — a client-provided student_code is
        preserved as legacy_source_code and never overrides the generated
        canonical STU-YYYY-NNNNNN; two students sharing the same provided
        code still receive distinct generated references (no 409)."""
        client, token, _ = admin_ctx
        first = _create_student_api(client, token)
        second = _create_student_api(client, token)  # same provided code
        assert first["student_code"] != second["student_code"]
        assert re.fullmatch(r"STU-\d{4}-\d{6}", first["student_code"]) is not None
        assert first["legacy_source_code"] == "STU-0001"
        assert second["legacy_source_code"] == "STU-0001"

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


# ---------------------------------------------------------------------------
# CAP-01 — server-side student search (GET /students?q=)
#
# The delegation proofs below capture the statements a request actually
# emitted with a ``before_cursor_execute`` listener, following the
# established style of
# tests/infrastructure/identity/test_authorization_performance.py (listener
# attached for the call, removed in teardown). Asserting the response rows
# alone cannot distinguish "the database filtered" from "Python filtered";
# the bound LIKE pattern and the bound LIMIT/OFFSET can.
# ---------------------------------------------------------------------------


@contextmanager
def _captured_sql(engine):
    captured: list[tuple[str, object]] = []

    def before_cursor_execute(
        conn, cursor, statement, parameters, context, executemany
    ):
        del conn, cursor, context, executemany
        captured.append((statement, parameters))

    event.listen(engine, "before_cursor_execute", before_cursor_execute)
    try:
        yield captured
    finally:
        event.remove(engine, "before_cursor_execute", before_cursor_execute)


def _student_reads(captured) -> list[tuple[str, object]]:
    """The SELECTs the request ran against ``students``."""
    return [
        (statement, parameters)
        for statement, parameters in captured
        if statement.lstrip().upper().startswith("SELECT")
        and "FROM students" in statement
    ]


def _bound(parameters) -> list:
    """Bound values of one statement, driver paramstyle agnostic."""
    if isinstance(parameters, dict):
        return list(parameters.values())
    if isinstance(parameters, (list, tuple)):
        return list(parameters)
    return [parameters]


def _seed_search_corpus(client, token) -> dict:
    """Two students whose authorized search columns share no substring, so
    every field-scoped assertion below has a negative case."""
    ada = _create_student_api(
        client, token,
        first_name="Ada", last_name="Lovelace",
        first_name_ar="آدا", last_name_ar="لوفلايس",
        email="ada.lovelace@example.com",
        phone="+213-770-11-22-33",
    )
    grace = _create_student_api(
        client, token,
        first_name="Grace", last_name="Hopper",
        first_name_ar="غريس", last_name_ar="هوبر",
        email="grace.hopper@example.net",
        phone="+213-661-44-55-66",
    )
    return {"ada": ada, "grace": grace}


def _seed_pagination_corpus(client, token, size: int = 3) -> list[dict]:
    """``size`` students that all match ``Turing`` — the paging corpus."""
    return [
        _create_student_api(
            client, token,
            first_name=f"Alan{index}", last_name="Turing",
            email=f"alan{index}.turing@example.com",
            phone=f"+213-555-00-00-{index:02d}",
        )
        for index in range(size)
    ]


def _search(client, token, q: str, **params) -> list[dict]:
    resp = client.get(
        "/students",
        params={"q": q, **params},
        headers=_auth(token),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _ids(rows: list[dict]) -> list[str]:
    return [row["id"] for row in rows]


class TestServerSideSearch:
    """CAP-01 — ``GET /students?q=``: one SQL page, tenant-scoped, gated by
    ``students.view``, with no ranking/normalisation/de-duplication."""

    def test_a_search_by_first_name(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        corpus = _seed_search_corpus(client, token)
        assert _ids(_search(client, token, "Ada")) == [corpus["ada"]["id"]]

    def test_b_search_by_last_name(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        corpus = _seed_search_corpus(client, token)
        assert _ids(_search(client, token, "Hopper")) == [
            corpus["grace"]["id"]
        ]

    def test_c_search_by_arabic_first_name(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        corpus = _seed_search_corpus(client, token)
        assert _ids(_search(client, token, "آدا")) == [corpus["ada"]["id"]]

    def test_d_search_by_arabic_last_name(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        corpus = _seed_search_corpus(client, token)
        assert _ids(_search(client, token, "هوبر")) == [
            corpus["grace"]["id"]
        ]

    def test_e_search_by_student_code(self, admin_ctx) -> None:
        """The canonical server-generated ``STU-YYYY-NNNNNN`` (never the
        client-supplied code, which is ``legacy_source_code``)."""
        client, token, _ = admin_ctx
        corpus = _seed_search_corpus(client, token)
        code = corpus["grace"]["student_code"]
        assert re.fullmatch(r"STU-\d{4}-\d{6}", code) is not None
        assert _ids(_search(client, token, code)) == [corpus["grace"]["id"]]

    def test_f_search_by_phone(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        corpus = _seed_search_corpus(client, token)
        assert _ids(_search(client, token, "770-11")) == [
            corpus["ada"]["id"]
        ]

    def test_g_search_by_email(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        corpus = _seed_search_corpus(client, token)
        assert _ids(_search(client, token, "grace.hopper")) == [
            corpus["grace"]["id"]
        ]

    def test_h_search_is_case_insensitive(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        corpus = _seed_search_corpus(client, token)
        for term in ("ada", "ADA", "aDa", "lOvElAcE"):
            assert _ids(_search(client, token, term)) == [
                corpus["ada"]["id"]
            ], term

    def test_i_search_is_tenant_isolated(
        self, client, admin_ctx, test_engine
    ) -> None:
        """A namesake in another school is unreachable — the predicate the
        database runs carries the authenticated tenant, so isolation is not
        a post-filter that could be forgotten."""
        _, token, _ = admin_ctx
        corpus = _seed_search_corpus(client, token)
        _provision_user(
            test_engine, "search-b@example.com", "password123",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other = _switch(
            client,
            _login(client, "search-b@example.com", "password123"),
            SCHOOL_B,
        )
        namesake = _create_student_api(
            client, other,
            first_name="Ada", last_name="Lovelace",
            email="ada.lovelace@school-b.example.com",
            phone="+213-770-11-22-33",
        )

        from_b = _search(client, other, "Lovelace")
        assert _ids(from_b) == [namesake["id"]]
        assert all(row["school_id"] == SCHOOL_B for row in from_b)

        from_a = _search(client, token, "Lovelace")
        assert _ids(from_a) == [corpus["ada"]["id"]]
        assert all(row["school_id"] == SCHOOL_A for row in from_a)

    def test_i2_client_supplied_tenant_id_is_ignored(self, admin_ctx) -> None:
        """Tenant authority is never client-controlled: an extra
        ``tenant_id``/``school_id`` query parameter changes nothing."""
        client, token, _ = admin_ctx
        corpus = _seed_search_corpus(client, token)
        rows = _search(
            client, token, "Lovelace",
            tenant_id=SCHOOL_B, school_id=SCHOOL_B,
        )
        assert _ids(rows) == [corpus["ada"]["id"]]
        assert rows[0]["school_id"] == SCHOOL_A

    def test_j_limit_is_respected(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _seed_pagination_corpus(client, token)
        full = _search(client, token, "Turing", limit=100)
        assert len(full) == 3
        assert _ids(_search(client, token, "Turing", limit=2)) == _ids(
            full
        )[:2]
        assert _ids(_search(client, token, "Turing", limit=1)) == _ids(
            full
        )[:1]

    def test_k_offset_is_respected(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _seed_pagination_corpus(client, token)
        full = _ids(_search(client, token, "Turing", limit=100))
        assert _ids(_search(client, token, "Turing", offset=2)) == full[2:]
        assert _ids(
            _search(client, token, "Turing", limit=1, offset=1)
        ) == full[1:2]
        # The pages partition the ordered result — no row repeated, none lost.
        paged = [
            row
            for page in range(3)
            for row in _ids(
                _search(client, token, "Turing", limit=1, offset=page)
            )
        ]
        assert paged == full

    def test_l_search_requires_authentication(self, client) -> None:
        resp = client.get("/students", params={"q": "Ada"})
        assert resp.status_code == 401, resp.text

    def test_m_search_requires_view_permission(
        self, client, test_engine
    ) -> None:
        _provision_user(
            test_engine, "nosearch@example.com", "password123",
            tenant_id=SCHOOL_A, permission_codes=("attendance.view",),
        )
        token = _switch(
            client,
            _login(client, "nosearch@example.com", "password123"),
            SCHOOL_A,
        )
        resp = client.get(
            "/students", params={"q": "Ada"}, headers=_auth(token)
        )
        assert resp.status_code == 403, resp.text

    def test_n_list_without_q_stays_compatible(self, admin_ctx) -> None:
        """The pre-CAP-01 contract: same rows, same shape, same default
        page, newest first — only the slice moved into SQL."""
        client, token, _ = admin_ctx
        corpus = _seed_search_corpus(client, token)
        resp = client.get("/students", headers=_auth(token))
        assert resp.status_code == 200, resp.text
        rows = resp.json()
        assert len(rows) == 2
        # created_at desc — the second student created comes first.
        assert _ids(rows) == [corpus["grace"]["id"], corpus["ada"]["id"]]
        codes = {row["student_code"] for row in rows}
        assert len(codes) == 2
        assert all(
            re.fullmatch(r"STU-\d{4}-\d{6}", code) is not None
            for code in codes
        )
        assert {row["legacy_source_code"] for row in rows} == {"STU-0001"}
        assert all(row["school_id"] == SCHOOL_A for row in rows)
        assert all("version" not in row for row in rows)
        assert all("tenant_id" not in row for row in rows)

    def test_n2_list_without_q_honours_limit_and_offset(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        _seed_pagination_corpus(client, token)
        resp = client.get(
            "/students", params={"limit": 100}, headers=_auth(token)
        )
        full = _ids(resp.json())
        assert len(full) == 3
        page = client.get(
            "/students",
            params={"limit": 2, "offset": 1},
            headers=_auth(token),
        )
        assert page.status_code == 200, page.text
        assert _ids(page.json()) == full[1:3]

    def test_empty_q_is_422(self, admin_ctx) -> None:
        """Existing API validation convention (``GET /guardians`` uses the
        same ``min_length=1``) — no invented empty-search semantics."""
        client, token, _ = admin_ctx
        _seed_search_corpus(client, token)
        resp = client.get(
            "/students", params={"q": ""}, headers=_auth(token)
        )
        assert resp.status_code == 422, resp.text

    def test_whitespace_only_q_matches_nothing(self, admin_ctx) -> None:
        """The Guardian ``search`` precedent: an empty needle never means
        "the whole tenant"."""
        client, token, _ = admin_ctx
        _seed_search_corpus(client, token)
        assert _search(client, token, "   ") == []

    def test_term_matching_nothing_returns_empty_list(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        _seed_search_corpus(client, token)
        assert _search(client, token, "Nobody-Here") == []

    def test_search_returns_the_unchanged_student_response(
        self, admin_ctx
    ) -> None:
        """``StudentResponse`` is untouched by CAP-01: a searched row is
        byte-for-byte the row ``GET /students/{id}`` returns."""
        client, token, _ = admin_ctx
        corpus = _seed_search_corpus(client, token)
        searched = _search(client, token, "Ada")[0]
        direct = client.get(
            f"/students/{corpus['ada']['id']}", headers=_auth(token)
        )
        assert direct.status_code == 200, direct.text
        assert searched == direct.json()


class TestSearchIsDelegatedToSql:
    """CAP-01 test-quality bar: the rows alone cannot show *where* the work
    happened, so these assert on the statements the request emitted."""

    def test_filter_is_a_sql_predicate(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        corpus = _seed_search_corpus(client, token)
        with _captured_sql(engine) as captured:
            rows = _search(client, token, "Ada")
        reads = _student_reads(captured)
        assert len(reads) == 1, reads
        statement, parameters = reads[0]
        # ILIKE on PG; ``lower(x) LIKE lower(?)`` on the sqlite test dialect.
        assert "like" in statement.lower(), statement
        assert "%Ada%" in _bound(parameters), parameters
        assert _ids(rows) == [corpus["ada"]["id"]]

    def test_pagination_is_a_sql_limit_offset(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_pagination_corpus(client, token)
        with _captured_sql(engine) as captured:
            rows = _search(client, token, "Turing", limit=2, offset=1)
        reads = _student_reads(captured)
        assert len(reads) == 1, reads
        statement, parameters = reads[0]
        upper = statement.upper()
        assert "LIMIT" in upper and "OFFSET" in upper, statement
        # The requested page is what the database was asked for.
        assert _bound(parameters)[-2:] == [2, 1], parameters
        assert len(rows) == 2

    def test_no_unbounded_students_read_is_emitted(self, admin_ctx) -> None:
        """Nothing reads the tenant to trim it afterwards: every students
        SELECT the request emits is tenant-scoped and LIMITed."""
        client, token, engine = admin_ctx
        _seed_pagination_corpus(client, token, size=4)
        with _captured_sql(engine) as captured:
            rows = _search(client, token, "Turing", limit=2)
        reads = _student_reads(captured)
        assert reads
        for statement, _ in reads:
            upper = statement.upper()
            assert "LIMIT" in upper, statement
            assert "TENANT_ID" in upper, statement
        assert len(rows) == 2

    def test_list_without_q_also_paginates_in_sql(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_pagination_corpus(client, token)
        with _captured_sql(engine) as captured:
            resp = client.get(
                "/students", params={"limit": 1}, headers=_auth(token)
            )
        assert resp.status_code == 200, resp.text
        reads = _student_reads(captured)
        assert len(reads) == 1, reads
        statement, parameters = reads[0]
        assert "LIMIT" in statement.upper(), statement
        assert "like" not in statement.lower(), statement
        assert _bound(parameters)[-2:] == [1, 0], parameters
        assert len(resp.json()) == 1
