"""ACT-12 (A-6) — bulk atomic attendance save.

``POST /sessions/{session_id}/attendance`` records the roster of one learning
session in a single unit of work, so a register is never half-recorded.

The act adds no rule. Every entry is admitted or refused by the six
invariants the single-record route already enforces (ADR-032 §4.4), in payload
order, with the same codes: missing enrollment/session 404, non-ACTIVE
enrollment 409, enrollment↔session group mismatch 422, future session 422,
already recorded 409.
Only the commit boundary changes, so a partially written register stops being
representable.

Nothing here overwrites a recorded value. Attendance corrections are rejected
vocabulary (A-3, OUT_OF_SCOPE under ADR-032), and a bulk route that edited an
existing row would implement them under another name — so a re-save is a
CONFLICT and the stored values are asserted unchanged.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from tests.api.business.test_attendance_api import (
    ADMIN_CODES,
    SCHOOL_A,
    SCHOOL_B,
    _auth,
    _create_session,
    _seed_enrollment,
    _seed_group,
)
from tests.api.business.test_groups_api import _login, _provision_user, _switch


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_attendance_bulk_api.db"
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


def _rows(engine) -> list[tuple]:
    session = Session(engine)
    try:
        return session.execute(
            text(
                "SELECT enrollment_id, session_id, status FROM "
                "attendance_records ORDER BY enrollment_id"
            )
        ).all()
    finally:
        session.close()


def _roster(*pairs: tuple[str, str]) -> dict:
    return {
        "entries": [
            {"enrollment_id": enrollment_id, "status": status}
            for enrollment_id, status in pairs
        ]
    }


def _save(client, token: str, session_id: str, payload: dict):
    return client.post(
        f"/sessions/{session_id}/attendance", json=payload, headers=_auth(token),
    )


class TestBulkRosterHappyPath:
    @pytest.fixture
    def ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        _seed_group(test_engine)
        for suffix in ("a", "b", "c"):
            _seed_enrollment(test_engine, enrollment_id=f"enr-{suffix}")
        session = _create_session(client, token)
        return client, token, test_engine, session["id"]

    def test_whole_roster_is_saved_in_one_call(self, ctx):
        client, token, engine, session_id = ctx
        resp = _save(
            client, token, session_id,
            _roster(("enr-a", "present"), ("enr-b", "absent"), ("enr-c", "late")),
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert [r["enrollment_id"] for r in body] == ["enr-a", "enr-b", "enr-c"]
        # Payload order is preserved and every record is anchored to the
        # session taken from the path (A-2).
        assert [r["status"] for r in body] == ["present", "absent", "late"]
        assert {r["session_id"] for r in body} == {session_id}
        assert {r["school_id"] for r in body} == {SCHOOL_A}
        assert len(_rows(engine)) == 3

    def test_all_four_statuses_are_accepted(self, ctx):
        client, token, engine, session_id = ctx
        _seed_enrollment(engine, enrollment_id="enr-d")
        resp = _save(
            client, token, session_id,
            _roster(
                ("enr-a", "present"), ("enr-b", "late"),
                ("enr-c", "absent"), ("enr-d", "excused"),
            ),
        )
        assert resp.status_code == 201, resp.text
        assert len(_rows(engine)) == 4

    def test_notes_are_carried_per_entry(self, ctx):
        client, token, _engine, session_id = ctx
        resp = _save(
            client, token, session_id,
            {
                "entries": [
                    {"enrollment_id": "enr-a", "status": "late", "notes": "bus"},
                    {"enrollment_id": "enr-b", "status": "present"},
                ]
            },
        )
        assert resp.status_code == 201, resp.text
        by_enrollment = {r["enrollment_id"]: r for r in resp.json()}
        assert by_enrollment["enr-a"]["notes"] == "bus"
        assert by_enrollment["enr-b"]["notes"] is None

    def test_saved_roster_is_readable_through_the_existing_route(self, ctx):
        client, token, _engine, session_id = ctx
        assert _save(
            client, token, session_id, _roster(("enr-a", "excused")),
        ).status_code == 201
        listed = client.get("/enrollments/enr-a/attendance", headers=_auth(token))
        assert listed.status_code == 200, listed.text
        assert [r["status"] for r in listed.json()] == ["excused"]

    def test_per_record_route_still_works(self, ctx):
        """The legacy per-record route is preserved (ADR-032 §5/§10)."""
        client, token, _engine, session_id = ctx
        resp = client.post(
            "/attendance",
            json={
                "enrollment_id": "enr-a", "session_id": session_id,
                "status": "present",
            },
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text


class TestBulkRosterIsAllOrNothing:
    """A partial failure must write ZERO rows. Non-atomic behaviour behind a
    bulk-shaped route would be worse than the honest per-student loop it
    replaces."""

    @pytest.fixture
    def ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        _seed_group(test_engine)
        for suffix in ("a", "b", "c"):
            _seed_enrollment(test_engine, enrollment_id=f"enr-{suffix}")
        session = _create_session(client, token)
        return client, token, test_engine, session["id"]

    def test_mid_roster_failure_writes_nothing(self, ctx):
        client, token, engine, session_id = ctx
        # enr-paused is refused (not ACTIVE); enr-a before it and enr-c after
        # it are both perfectly valid, so a per-student loop would have written
        # two rows here.
        _seed_enrollment(engine, enrollment_id="enr-paused", status="PAUSED")
        resp = _save(
            client, token, session_id,
            _roster(
                ("enr-a", "present"), ("enr-paused", "present"), ("enr-c", "present"),
            ),
        )
        assert resp.status_code == 409, resp.text
        assert _rows(engine) == []
        # The operator learns which entry failed and that nothing was saved
        # (the platform envelope carries the text under ``message``).
        message = resp.json()["message"]
        assert "enr-paused" in message
        assert "no attendance was saved" in message

    def test_unknown_enrollment_anywhere_writes_nothing(self, ctx):
        client, token, engine, session_id = ctx
        resp = _save(
            client, token, session_id,
            _roster(("enr-a", "present"), ("ghost", "present")),
        )
        assert resp.status_code == 404, resp.text
        assert _rows(engine) == []

    def test_group_mismatch_anywhere_writes_nothing(self, ctx):
        client, token, engine, session_id = ctx
        _seed_group(engine, group_id="grp-b", code="G-2")
        # enr-elsewhere is ACTIVE but sits in another group, so it fails the
        # enrollment-session group match.
        _seed_enrollment(
            engine, enrollment_id="enr-elsewhere", current_group_id="grp-b",
        )
        resp = _save(
            client, token, session_id,
            _roster(("enr-a", "present"), ("enr-elsewhere", "present")),
        )
        assert resp.status_code == 422, resp.text
        assert _rows(engine) == []

    def test_repeated_enrollment_in_one_roster_writes_nothing(self, ctx):
        client, token, engine, session_id = ctx
        # Two lines for one student would breach per-(enrollment, session)
        # uniqueness halfway through the batch.
        resp = _save(
            client, token, session_id,
            _roster(("enr-a", "present"), ("enr-a", "absent")),
        )
        assert resp.status_code == 409, resp.text
        assert _rows(engine) == []

    def test_empty_roster_is_rejected(self, ctx):
        client, token, engine, session_id = ctx
        resp = _save(client, token, session_id, {"entries": []})
        assert resp.status_code == 422, resp.text
        assert _rows(engine) == []

    def test_unknown_session_writes_nothing(self, ctx):
        client, token, engine, _session_id = ctx
        resp = _save(client, token, "no-such-session", _roster(("enr-a", "present")))
        assert resp.status_code == 404, resp.text
        assert _rows(engine) == []

    def test_future_session_writes_nothing(self, ctx):
        client, token, engine, _session_id = ctx
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        future = _create_session(
            client, token, starts_at=f"{tomorrow}T09:00:00",
        )
        resp = _save(client, token, future["id"], _roster(("enr-a", "present")))
        assert resp.status_code == 422, resp.text
        assert _rows(engine) == []


class TestBulkRosterIsNotACorrectionPath:
    """A-3: attendance corrections are rejected vocabulary. The bulk route
    must never overwrite a value that is already recorded."""

    @pytest.fixture
    def ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        _seed_group(test_engine)
        for suffix in ("a", "b"):
            _seed_enrollment(test_engine, enrollment_id=f"enr-{suffix}")
        session = _create_session(client, token)
        return client, token, test_engine, session["id"]

    def test_re_save_is_refused_and_changes_nothing(self, ctx):
        client, token, engine, session_id = ctx
        assert _save(
            client, token, session_id,
            _roster(("enr-a", "present"), ("enr-b", "absent")),
        ).status_code == 201
        before = _rows(engine)

        # The same roster with the statuses SWAPPED: if the bulk route were an
        # edit path, this would overwrite both recorded values.
        resp = _save(
            client, token, session_id,
            _roster(("enr-a", "absent"), ("enr-b", "present")),
        )
        assert resp.status_code == 409, resp.text
        assert _rows(engine) == before

    def test_partially_recorded_roster_cannot_be_topped_up(self, ctx):
        client, token, engine, session_id = ctx
        assert _save(
            client, token, session_id, _roster(("enr-a", "present")),
        ).status_code == 201
        before = _rows(engine)

        # enr-a is recorded, enr-b is not. Atomicity means the batch is refused
        # whole rather than quietly writing the missing half.
        resp = _save(
            client, token, session_id,
            _roster(("enr-a", "present"), ("enr-b", "present")),
        )
        assert resp.status_code == 409, resp.text
        assert _rows(engine) == before

    def test_a_second_session_is_a_separate_register(self, ctx):
        client, token, engine, session_id = ctx
        assert _save(
            client, token, session_id, _roster(("enr-a", "present")),
        ).status_code == 201
        # Uniqueness is per (enrollment, session), so the same student is
        # recordable again for a different session.
        other = _create_session(client, token, starts_at="2026-08-04T09:00:00")
        assert _save(
            client, token, other["id"], _roster(("enr-a", "absent")),
        ).status_code == 201
        assert len(_rows(engine)) == 2


class TestBulkRosterActorModel:
    """A-1: Reception/Admission records, Teacher is view-only. The bulk shape
    reuses ``attendance.record``, so it opens no new recording path."""

    def test_requires_authentication(self, client):
        resp = client.post(
            "/sessions/any-session/attendance",
            json={"entries": [{"enrollment_id": "e", "status": "present"}]},
        )
        assert resp.status_code == 401

    def test_teacher_is_still_refused(self, client, test_engine):
        _provision_user(
            test_engine, "teacher@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("attendance.view",),
        )
        token = _switch(
            client, _login(client, "teacher@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/sessions/any-session/attendance",
            json={"entries": [{"enrollment_id": "enr-a", "status": "present"}]},
            headers=_auth(token),
        )
        assert resp.status_code == 403, resp.text

    def test_create_permission_alone_is_not_enough(self, client, test_engine):
        _provision_user(
            test_engine, "creator@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("attendance.view", "attendance.create"),
        )
        token = _switch(
            client, _login(client, "creator@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/sessions/any-session/attendance",
            json={"entries": [{"enrollment_id": "enr-a", "status": "present"}]},
            headers=_auth(token),
        )
        assert resp.status_code == 403, resp.text


class TestBulkRosterTenantIsolation:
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
        _seed_enrollment(test_engine, enrollment_id="enr-a", tenant=SCHOOL_A)
        session_a = _create_session(client, token_a)
        return client, token_a, token_b, test_engine, session_a["id"]

    def test_cross_tenant_session_is_forbidden(self, two_tenants):
        """Ownership probe on the session path parameter (ID-008A F4):
        cross-tenant is 403, never data and never a silent 404."""
        client, _token_a, token_b, engine, session_a = two_tenants
        resp = _save(client, token_b, session_a, _roster(("enr-a", "present")))
        assert resp.status_code == 403, resp.text
        assert _rows(engine) == []

    def test_cross_tenant_enrollment_writes_nothing(self, two_tenants):
        client, token_a, token_b, engine, _session_a = two_tenants
        # Tenant B has its own group, enrollment and session; tenant A's
        # enrollment must not be recordable against it.
        _seed_group(engine, group_id="grp-b", code="G-2", tenant=SCHOOL_B)
        session_b = _create_session(client, token_b, group_id="grp-b")
        resp = _save(client, token_b, session_b["id"], _roster(("enr-a", "present")))
        assert resp.status_code == 404, resp.text
        assert _rows(engine) == []
        del token_a

    def test_each_tenant_records_its_own_roster(self, two_tenants):
        client, token_a, token_b, engine, session_a = two_tenants
        _seed_group(engine, group_id="grp-b", code="G-2", tenant=SCHOOL_B)
        _seed_enrollment(
            engine, enrollment_id="enr-b", tenant=SCHOOL_B,
            current_group_id="grp-b",
        )
        session_b = _create_session(client, token_b, group_id="grp-b")
        assert _save(
            client, token_a, session_a, _roster(("enr-a", "present")),
        ).status_code == 201
        assert _save(
            client, token_b, session_b["id"], _roster(("enr-b", "present")),
        ).status_code == 201
        assert [r[0] for r in _rows(engine)] == ["enr-a", "enr-b"]
