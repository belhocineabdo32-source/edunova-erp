"""BCMP-005 (Attendance BC) — attendance API end-to-end tests (ADR-032 §5/§10).

Covers (legacy surface preserved verbatim — 4 endpoints / no version in
payloads / same permission codes): authorization gates (attendance.view/
create/record), create-list session parity, the full RecordAttendance
invariant matrix (duplicate 409, non-ACTIVE enrollment 409, enrollment↔
session group mismatch 422, future session 422, missing enrollment/session
404), tenant
isolation (cross-tenant enrollment ownership probe → 403, tenant-scoped
lists), and the lowercase-API ↔ PG-name-token schema-boundary mapping.
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import date, timedelta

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

    def test_future_session_422(self, admin_ctx):
        client, token, engine = admin_ctx
        _seed_group(engine)
        _seed_enrollment(engine)
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        session = _create_session(
            client, token, starts_at=f"{tomorrow}T09:00:00",
        )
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
        assert "future" in resp.text.lower()

    def test_session_later_today_is_recordable(self, admin_ctx):
        # "Today and past" includes a session later today: the register is
        # taken while the class runs, so the guard compares calendar days.
        client, token, engine = admin_ctx
        _seed_group(engine)
        _seed_enrollment(engine)
        today = date.today().isoformat()
        session = _create_session(
            client, token, starts_at=f"{today}T23:59:00",
        )
        resp = client.post(
            "/attendance",
            json={
                "enrollment_id": "enr-a",
                "session_id": session["id"],
                "status": "present",
            },
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text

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


# ---------------------------------------------------------------------------
# CAP-02 — operational list pagination
# ---------------------------------------------------------------------------


@contextmanager
def _captured_sql(engine):
    """Every statement the engine executes inside the block (CAP-01 precedent)."""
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


def _session_reads(captured) -> list[tuple[str, object]]:
    """The SELECTs the request ran against ``learning_sessions``."""
    return [
        (statement, parameters)
        for statement, parameters in captured
        if statement.lstrip().upper().startswith("SELECT")
        and "FROM learning_sessions" in statement
    ]


def _bound(parameters) -> list:
    """Bound values of one statement, driver paramstyle agnostic."""
    if isinstance(parameters, dict):
        return list(parameters.values())
    if isinstance(parameters, (list, tuple)):
        return list(parameters)
    return [parameters]


class TestSessionsPagination:
    """CAP-02 - ``GET /sessions`` is one bounded page resolved by SQL.

    The wire contract is untouched: the same ``limit``/``offset`` parameters
    (same names, same ADR-043 bounds and defaults) and the same bare JSON
    array, with no envelope and no total count. What changed is where the
    bound is applied - the database now decides which rows travel, instead of
    Python slicing an unbounded tenant read.

    Nothing scheduling-related is added: no recurrence, no room as a resource,
    no holiday calendar, no conflict detection, no lesson linkage.
    """

    SMALL = 6
    OVER_DEFAULT = 22  # more rows than the ADR-043 default limit of 20

    def _seed(self, client, test_engine, count: int):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        _seed_group(test_engine)
        # Distinct, increasing ``starts_at`` so the ``starts_at`` desc order
        # this route has always used is the exact reverse of creation order.
        ids = [
            _create_session(
                client, token, starts_at=f"2026-08-03T09:{i:02d}:00",
            )["id"]
            for i in range(count)
        ]
        return token, ids

    @pytest.fixture
    def small(self, client, test_engine):
        token, ids = self._seed(client, test_engine, self.SMALL)
        return client, token, ids

    @pytest.fixture
    def over_default(self, client, test_engine):
        token, ids = self._seed(client, test_engine, self.OVER_DEFAULT)
        return client, token, ids

    @staticmethod
    def _page(client, token, **params) -> list[dict]:
        resp = client.get("/sessions", params=params, headers=_auth(token))
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert isinstance(body, list), "the response shape stays a bare list"
        return body

    @classmethod
    def _ids(cls, client, token, **params) -> list[str]:
        return [s["id"] for s in cls._page(client, token, **params)]

    def test_default_page_is_bounded(self, over_default):
        client, token, ids = over_default
        assert len(ids) == self.OVER_DEFAULT
        newest_first = list(reversed(ids))
        assert self._ids(client, token) == newest_first[:20]

    def test_the_default_bound_is_not_the_tenant_total(self, over_default):
        client, token, ids = over_default
        assert self._ids(client, token, limit=100) == list(reversed(ids))

    def test_explicit_limit_bounds_the_page(self, small):
        client, token, ids = small
        newest_first = list(reversed(ids))
        assert self._ids(client, token, limit=1) == newest_first[:1]
        assert self._ids(client, token, limit=4) == newest_first[:4]
        assert self._ids(client, token, limit=100) == newest_first

    def test_explicit_offset_walks_the_unchanged_order(self, small):
        client, token, ids = small
        newest_first = list(reversed(ids))
        for offset in range(len(newest_first) + 2):
            assert self._ids(client, token, limit=2, offset=offset) == (
                newest_first[offset : offset + 2]
            ), offset

    def test_pages_neither_repeat_nor_drop_a_row(self, small):
        client, token, ids = small
        walked: list[str] = []
        for offset in range(0, len(ids) + 2, 2):
            walked.extend(self._ids(client, token, limit=2, offset=offset))
        assert walked == list(reversed(ids))
        assert len(set(walked)) == len(ids)

    def test_offset_past_the_end_is_an_empty_page(self, small):
        client, token, ids = small
        assert self._ids(client, token, offset=len(ids)) == []
        assert self._ids(client, token, limit=100, offset=1000) == []

    def test_pagination_bounds_are_validated(self, small):
        client, token, _ = small
        for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}):
            resp = client.get("/sessions", params=params, headers=_auth(token))
            assert resp.status_code == 422, (params, resp.text)

    def test_the_order_stays_starts_at_descending(self, small):
        client, token, _ = small
        starts = [s["starts_at"] for s in self._page(client, token, limit=100)]
        assert starts == sorted(starts, reverse=True)
        # ...and each page is a window on that same order.
        page = self._page(client, token, limit=3, offset=1)
        assert [s["starts_at"] for s in page] == starts[1:4]

    def test_the_response_shape_is_unchanged(self, small):
        client, token, _ = small
        row = self._page(client, token, limit=1)[0]
        # Legacy schema shape: no version, no pagination envelope keys.
        assert "version" not in row
        assert {"id", "group_id", "starts_at", "duration_minutes", "school_id"} <= (
            set(row)
        )

    def test_pagination_does_not_bypass_the_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        resp = client.get(
            "/sessions", params={"limit": 1, "offset": 0}, headers=_auth(token),
        )
        assert resp.status_code == 403, resp.text
        assert client.get(
            "/sessions", params={"limit": 1, "offset": 0},
        ).status_code == 401

    def test_the_page_is_resolved_by_sql(self, small, test_engine):
        client, token, _ = small
        with _captured_sql(test_engine) as captured:
            assert len(self._ids(client, token, limit=2, offset=1)) == 2
        reads = _session_reads(captured)
        assert len(reads) == 1, f"the page must be ONE bounded read, got {len(reads)}"
        statement, parameters = reads[0]
        upper = statement.upper()
        assert "LIMIT" in upper and "OFFSET" in upper, statement
        assert _bound(parameters)[-2:] == [2, 1], parameters
        assert "TENANT_ID" in upper, statement

    def test_no_read_of_sessions_is_unbounded(self, over_default, test_engine):
        """The list never loads the tenant's sessions to slice them after."""
        client, token, _ = over_default
        for params in ({}, {"limit": 3}, {"limit": 3, "offset": 2}, {"offset": 21}):
            with _captured_sql(test_engine) as captured:
                resp = client.get("/sessions", params=params, headers=_auth(token))
            assert resp.status_code == 200, resp.text
            reads = _session_reads(captured)
            assert reads, params
            for statement, _parameters in reads:
                upper = statement.upper()
                assert "LIMIT" in upper, (params, statement)
                assert "TENANT_ID" in upper, (params, statement)
            # A bounded read cannot return more rows than the page it served.
            assert len(resp.json()) <= params.get("limit", 20)


class TestSessionsPaginationTenantIsolation:
    """CAP-02 - a page of sessions is a page of the caller's tenant only.

    The tenant predicate lives in the same statement as ``LIMIT``/``OFFSET``
    (ADR-028 §9 / P3), so no offset can walk past one tenant's rows into
    another's.
    """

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
        _seed_group(test_engine, tenant=SCHOOL_A)
        _seed_group(test_engine, group_id="grp-b", code="G-2", tenant=SCHOOL_B)
        ids_a = [
            _create_session(
                client, token_a, starts_at=f"2026-08-03T09:{i:02d}:00",
            )["id"]
            for i in range(3)
        ]
        ids_b = [
            _create_session(
                client, token_b, group_id="grp-b",
                starts_at=f"2026-08-03T10:{i:02d}:00",
            )["id"]
            for i in range(3)
        ]
        return client, token_a, token_b, ids_a, ids_b

    @staticmethod
    def _ids(client, token, **params) -> list[str]:
        resp = client.get("/sessions", params=params, headers=_auth(token))
        assert resp.status_code == 200, resp.text
        return [s["id"] for s in resp.json()]

    def test_a_page_holds_only_the_callers_rows(self, two_tenants):
        client, token_a, token_b, ids_a, ids_b = two_tenants
        assert self._ids(client, token_a, limit=100) == list(reversed(ids_a))
        assert self._ids(client, token_b, limit=100) == list(reversed(ids_b))

    def test_no_offset_reaches_another_tenants_rows(self, two_tenants):
        client, token_a, token_b, ids_a, ids_b = two_tenants
        for offset in (3, 4, 50):
            assert self._ids(client, token_a, limit=100, offset=offset) == []
            assert self._ids(client, token_b, limit=100, offset=offset) == []
        # Every row a tenant can page to is its own.
        for offset in range(3):
            assert set(
                self._ids(client, token_a, limit=1, offset=offset)
            ) <= set(ids_a)
            assert set(
                self._ids(client, token_b, limit=1, offset=offset)
            ) <= set(ids_b)

    def test_the_tenant_predicate_shares_the_bounded_statement(
        self, two_tenants, test_engine,
    ):
        client, token_a, _token_b, _ids_a, _ids_b = two_tenants
        with _captured_sql(test_engine) as captured:
            resp = client.get(
                "/sessions", params={"limit": 2, "offset": 0},
                headers=_auth(token_a),
            )
        assert resp.status_code == 200, resp.text
        reads = _session_reads(captured)
        assert len(reads) == 1
        statement, parameters = reads[0]
        upper = statement.upper()
        assert "TENANT_ID" in upper and "LIMIT" in upper, statement
        assert SCHOOL_A in _bound(parameters), parameters
