"""ACT-28 — teacher-assignment API tests (authorized by GOV-11).

These pin the *conditions* of the authorization, not only the happy path:

  * **The gate is ``groups.*``.** A principal holding the baseline ``Teacher``
    permission family (``teaching.view`` + ``teaching.update``) is refused on
    every write. GOV-11 §2 A chose ``groups.*`` precisely because that role
    holds no ``groups.*`` code, so a ``teaching.*`` gate would have handed the
    coordinator's staffing authority to every teacher and overturned R8.
  * **Unassign closes an interval.** A teacher change leaves TWO rows and the
    earlier row keeps its ``effective_from`` and its meaning (R4/R5). No
    DELETE route exists, so DELETE is 405 by construction.
  * **One active PRIMARY per group per effective time** (R12) → 409, while
    CO_TEACHER and SUBSTITUTE coexist with it.
  * **No compensation field**, even though the seeded teacher HAS a salary —
    T-8 is a live defect and GD-6 is unruled, so a new surface must not carry
    it (GOV-11 §4.4). And no ``version`` at the boundary (ADR-028 P4 / TI-5).
  * **Capability is not a precondition** (GOV-11 §3): assignments succeed with
    ``teacher_subject_capability`` empty, and the table stays empty.
  * **Tenant isolation**: 403 cross-tenant, 404 missing (ID-008A F4).
  * **Lesson teacher data is untouched** (R5/R6) — assignments write only
    their own table.

The acceptance target is the read: "who teaches Group A?" answered from the
group (GOV-11 §4.6, Product Truth §9 T-4 / §21.2).
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.infrastructure.persistence.teacher_assignment.tables import (
    group_teacher_assignment_table,
    teacher_subject_capability_table,
)
from app.main import app
from tests.api.business.test_business_authorization import (
    _login,
    _provision_user,
    _switch,
)

TENANT_A = "tenant-a"
TENANT_B = "tenant-b"

# GOV-11 §2 — the coordinator gate. ``teachers.view`` is included because the
# read surface resolves teacher NAMES with it (§4.4); it gates nothing here.
COORD_CODES = (
    "groups.view", "groups.create", "groups.update", "teachers.view",
)

# The baseline ``Teacher`` role from ``scripts/seed_identity_roles.py``,
# verbatim. It holds no ``groups.*`` code — the reason the gate is ``groups.*``.
TEACHER_ROLE_CODES = (
    "students.view", "students.update", "teachers.view",
    "attendance.view", "teaching.view", "teaching.update",
)

GROUP_PAYLOAD = {
    "code": "G-001",
    "name": "Alpha",
    "branch": None,
    "min_capacity": 5,
    "max_capacity": 20,
    "subject_id": "subject-a",
    "program_id": "program-a",
    "level_id": "level-a",
}

# Any of these keys on an assignment response would widen the T-8 salary
# defect onto a new surface (GOV-11 §4.4). ``version`` is here too: it is the
# concurrency token and never crosses the boundary (ADR-028 P4 / TI-5).
FORBIDDEN_KEYS = {
    "salary", "rate", "hourly_rate", "wage", "pay", "payroll",
    "compensation", "remuneration", "cost", "amount", "fee", "version",
}

@pytest.fixture(scope="module")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_teacher_assignment_api.db"
    engine = create_engine(
        f"sqlite:///{db_path}", connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        del connection_record
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    # BCMP-015 (ADR-041 §8): the frozen legacy ORM ``teachers`` model lacks the
    # additive modernization columns; apply the live migration shape (the
    # test_teacher_anchor precedent) so the tenant-scoped Teacher repository
    # the reference validator uses can read a row at all.
    with engine.begin() as conn:
        for ddl in (
            "ALTER TABLE teachers ADD COLUMN tenant_id VARCHAR(36)",
            "ALTER TABLE teachers ADD COLUMN version INTEGER DEFAULT 1",
            "ALTER TABLE teachers ADD COLUMN is_active BOOLEAN DEFAULT 1",
            "ALTER TABLE teachers ADD COLUMN first_name VARCHAR(100)",
            "ALTER TABLE teachers ADD COLUMN last_name VARCHAR(100)",
            "ALTER TABLE teachers ADD COLUMN email VARCHAR(255)",
            "ALTER TABLE teachers ADD COLUMN phone VARCHAR(20)",
        ):
            conn.execute(text(ddl))
    # ACT-28 adds NO migration: both tables already exist in the live schema
    # (migration q1b2c3d4e5f6). The greenfield MetaData is separate from
    # ``Base``, so the sqlite harness creates them explicitly.
    group_teacher_assignment_table.create(engine)
    teacher_subject_capability_table.create(engine)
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
        # Greenfield tables live on their own MetaData — clean them too.
        conn.execute(group_teacher_assignment_table.delete())
        conn.execute(teacher_subject_capability_table.delete())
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


def _seed_refs(engine, tenant_id: str = TENANT_A) -> None:
    """Schools + the academic references a Group needs (ADR-044 Phase 1 Q2:
    Level is Curriculum-scoped)."""
    from app.models.curriculum import Curriculum
    from app.models.level import Level
    from app.models.program import Program
    from app.models.school import School
    from app.models.subject import Subject

    suffix = "a" if tenant_id == TENANT_A else "b"
    with Session(engine) as session:
        session.add_all([
            School(id=tenant_id, name=f"School {suffix.upper()}",
                   code=f"SCHOOL-{suffix.upper()}",
                   email=f"school-{suffix}@example.com"),
            Subject(id=f"subject-{suffix}", school_id=tenant_id,
                    code=f"SUB{suffix.upper()}", name="Math"),
            Program(id=f"program-{suffix}", school_id=tenant_id,
                    code=f"P{suffix.upper()}", name="Prog"),
            Curriculum(id=f"curriculum-{suffix}", school_id=tenant_id,
                       tenant_id=tenant_id, version=1,
                       program_id=f"program-{suffix}", code="CUR",
                       name="Default"),
            Level(id=f"level-{suffix}", school_id=tenant_id,
                  curriculum_id=f"curriculum-{suffix}",
                  code=f"L{suffix.upper()}", name="Level One"),
        ])
        session.commit()


def _seed_teacher(
    engine,
    teacher_id: str,
    tenant_id: str = TENANT_A,
    *,
    employee_code: str = "EMP-001",
    first_name: str = "Amina",
    last_name: str = "Bensalem",
    salary: str = "48000.00",
) -> str:
    """Seed a teacher WITH a salary on purpose.

    T-8 records a live defect: any holder of ``teachers.view`` can read
    ``teachers.salary``. This act must not widen it, so every response-shape
    test below runs against a teacher who actually has a salary — an absent
    key then proves the schema, not an empty fixture.
    """
    from app.models.teacher import Teacher
    from app.models.user import User

    with Session(engine) as session:
        anchor = User(
            school_id=tenant_id,
            first_name=first_name,
            last_name=last_name,
            email=f"{teacher_id}@example.com",
            password_hash="not-a-verifiable-hash",
            is_active=True,
        )
        session.add(anchor)
        session.flush()
        session.add(Teacher(
            id=teacher_id,
            user_id=anchor.id,
            employee_code=employee_code,
            specialization="Arabic",
            qualification="Licence",
            salary=salary,
        ))
        session.commit()
    with engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE teachers SET tenant_id = :t, version = 1, "
                "is_active = 1, first_name = :f, last_name = :l, "
                "email = :e WHERE id = :id"
            ),
            {"t": tenant_id, "f": first_name, "l": last_name,
             "e": f"{teacher_id}@example.com", "id": teacher_id},
        )
    return teacher_id


def _coord(
    client, engine, tenant_id: str = TENANT_A, *,
    email: str = "coord@example.com",
    codes: tuple[str, ...] = COORD_CODES,
) -> str:
    """A tenant-switched token for a principal holding exactly ``codes``.

    ``role_name`` is derived from the email: ``_provision_user`` keys roles by
    name and REUSES an existing one with its permissions intact, so two
    principals in one tenant would otherwise silently share the first one's
    codes — which would make every "insufficient permission" test pass for the
    wrong reason.
    """
    _provision_user(
        engine, email, "password1",
        tenant_id=tenant_id, permission_codes=codes,
        role_name=f"role-{tenant_id}-{email.split('@')[0]}",
    )
    return _switch(client, _login(client, email, "password1"), tenant_id)


def _make_group(client, token: str, **overrides) -> str:
    payload = {**GROUP_PAYLOAD, **overrides}
    resp = client.post("/groups", json=payload, headers=_auth(token))
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _assert_no_forbidden_keys(payload) -> None:
    """Recursive: no compensation key and no ``version`` anywhere in a body."""
    if isinstance(payload, dict):
        leaked = FORBIDDEN_KEYS & set(payload)
        assert not leaked, f"forbidden key(s) exposed: {sorted(leaked)}"
        for value in payload.values():
            _assert_no_forbidden_keys(value)
    elif isinstance(payload, list):
        for item in payload:
            _assert_no_forbidden_keys(item)


def _capability_rows(engine) -> int:
    with engine.connect() as conn:
        return conn.execute(
            text("SELECT COUNT(*) FROM teacher_subject_capability")
        ).scalar_one()


class TestTeacherAssignmentAuthorization:
    """GOV-11 §2 — the gate is ``groups.*``, and that is deliberate."""

    def test_requires_authentication(self, client):
        assert client.get("/groups/g1/teachers").status_code == 401
        assert client.post("/groups/g1/teachers", json={}).status_code == 401
        assert client.post(
            "/groups/g1/teachers/a1/end", json={},
        ).status_code == 401
        assert client.get("/teachers/t1/groups").status_code == 401

    def test_read_requires_groups_view(self, client, test_engine):
        _seed_refs(test_engine)
        token = _coord(client, test_engine, email="nobody@example.com", codes=())
        assert client.get(
            "/groups/g1/teachers", headers=_auth(token),
        ).status_code == 403
        assert client.get(
            "/teachers/t1/groups", headers=_auth(token),
        ).status_code == 403

    def test_teaching_update_alone_cannot_assign(self, client, test_engine):
        """The pinning test of GOV-11 §2.

        A principal holding the baseline ``Teacher`` role — ``teaching.view``
        AND ``teaching.update``, but no ``groups.*`` — is refused. 403 here is
        the intended behaviour, not a gap: a ``teaching.*`` gate would have
        handed staffing authority to every teacher and overturned R8.
        """
        _seed_refs(test_engine)
        coord = _coord(client, test_engine)
        teacher_id = _seed_teacher(test_engine, "teacher-1")
        group_id = _make_group(client, coord)
        created = client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": "2026-09-01"},
            headers=_auth(coord),
        )
        assert created.status_code == 201, created.text

        staff = _coord(
            client, test_engine, email="staff@example.com",
            codes=TEACHER_ROLE_CODES,
        )
        assert "groups.update" not in TEACHER_ROLE_CODES
        assert client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": "2027-01-01"},
            headers=_auth(staff),
        ).status_code == 403
        assert client.post(
            f"/groups/{group_id}/teachers/{created.json()['id']}/end",
            json={"effective_to": "2026-12-31"},
            headers=_auth(staff),
        ).status_code == 403

    def test_groups_view_alone_cannot_write(self, client, test_engine):
        _seed_refs(test_engine)
        coord = _coord(client, test_engine)
        teacher_id = _seed_teacher(test_engine, "teacher-1")
        group_id = _make_group(client, coord)
        viewer = _coord(
            client, test_engine, email="viewer@example.com",
            codes=("groups.view",),
        )
        assert client.get(
            f"/groups/{group_id}/teachers", headers=_auth(viewer),
        ).status_code == 200
        assert client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": "2026-09-01"},
            headers=_auth(viewer),
        ).status_code == 403


class TestAssignAndList:
    """GOV-11 §4.6 — "who teaches Group A?" answered from the group."""

    @pytest.fixture
    def ctx(self, client, test_engine):
        _seed_refs(test_engine)
        token = _coord(client, test_engine)
        teacher_id = _seed_teacher(test_engine, "teacher-1")
        group_id = _make_group(client, token)
        return client, test_engine, token, group_id, teacher_id

    def test_assign_then_read_from_the_group(self, ctx):
        client, _engine, token, group_id, teacher_id = ctx
        created = client.post(
            f"/groups/{group_id}/teachers",
            json={
                "teacher_id": teacher_id,
                "effective_from": "2026-09-01",
                "role": "PRIMARY",
                "notes": "Rentrée",
            },
            headers=_auth(token),
        )
        assert created.status_code == 201, created.text
        body = created.json()
        assert body["group_id"] == group_id
        assert body["teacher_id"] == teacher_id
        assert body["role"] == "PRIMARY"
        assert body["school_id"] == TENANT_A  # ADR-027 mirror
        assert body["effective_from"] == "2026-09-01"
        assert body["effective_to"] is None
        assert body["notes"] == "Rentrée"

        listed = client.get(
            f"/groups/{group_id}/teachers", headers=_auth(token),
        )
        assert listed.status_code == 200, listed.text
        rows = listed.json()
        assert [r["id"] for r in rows] == [body["id"]]
        assert rows[0]["teacher_id"] == teacher_id

    def test_role_defaults_to_primary(self, ctx):
        client, _engine, token, group_id, teacher_id = ctx
        resp = client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": "2026-09-01"},
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        assert resp.json()["role"] == "PRIMARY"

    def test_unknown_role_is_rejected_by_the_schema(self, ctx):
        """R3 — the roles are exactly PRIMARY / CO_TEACHER / SUBSTITUTE."""
        client, _engine, token, group_id, teacher_id = ctx
        resp = client.post(
            f"/groups/{group_id}/teachers",
            json={
                "teacher_id": teacher_id,
                "effective_from": "2026-09-01",
                "role": "HEAD_OF_DEPARTMENT",
            },
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_unknown_teacher_is_404(self, ctx):
        client, _engine, token, group_id, _teacher_id = ctx
        resp = client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": "no-such-teacher",
                  "effective_from": "2026-09-01"},
            headers=_auth(token),
        )
        assert resp.status_code == 404, resp.text

    def test_teacher_side_read_answers_which_groups(self, ctx):
        client, _engine, token, group_id, teacher_id = ctx
        client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": "2026-09-01"},
            headers=_auth(token),
        )
        resp = client.get(
            f"/teachers/{teacher_id}/groups", headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert [r["group_id"] for r in resp.json()] == [group_id]

    def test_empty_group_lists_nothing(self, ctx):
        client, _engine, token, group_id, _teacher_id = ctx
        resp = client.get(
            f"/groups/{group_id}/teachers", headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json() == []

    def test_capability_is_not_a_precondition_and_stays_empty(self, ctx):
        """GOV-11 §3 / R1 — capability is a record, never a gate.

        The assignment succeeds with ``teacher_subject_capability`` empty, and
        the write does not populate it as a side effect: nothing in this act
        may become an eligibility rule no ratification establishes.
        """
        client, engine, token, group_id, teacher_id = ctx
        assert _capability_rows(engine) == 0
        resp = client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": "2026-09-01"},
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        assert _capability_rows(engine) == 0


class TestUnassignClosesTheInterval:
    """R4/R5 — "unassign" means closing an interval, never deleting a row."""

    @pytest.fixture
    def ctx(self, client, test_engine):
        _seed_refs(test_engine)
        token = _coord(client, test_engine)
        first = _seed_teacher(test_engine, "teacher-1")
        second = _seed_teacher(
            test_engine, "teacher-2", employee_code="EMP-002",
            first_name="Karim", last_name="Haddad",
        )
        group_id = _make_group(client, token)
        return client, test_engine, token, group_id, first, second

    def _assign(self, client, token, group_id, teacher_id, frm, **extra):
        resp = client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": frm, **extra},
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        return resp.json()

    def test_end_closes_the_row_it_does_not_remove_it(self, ctx):
        client, engine, token, group_id, first, _second = ctx
        created = self._assign(client, token, group_id, first, "2026-09-01")
        resp = client.post(
            f"/groups/{group_id}/teachers/{created['id']}/end",
            json={"effective_to": "2026-12-31"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        closed = resp.json()
        assert closed["id"] == created["id"]
        assert closed["effective_from"] == "2026-09-01"  # unchanged (R5)
        assert closed["effective_to"] == "2026-12-31"
        with engine.connect() as conn:
            assert conn.execute(
                text("SELECT COUNT(*) FROM group_teacher_assignment")
            ).scalar_one() == 1

    def test_a_teacher_change_leaves_two_rows(self, ctx):
        """The history question: "who taught it before?" stays answerable."""
        client, _engine, token, group_id, first, second = ctx
        created = self._assign(client, token, group_id, first, "2026-09-01")
        client.post(
            f"/groups/{group_id}/teachers/{created['id']}/end",
            json={"effective_to": "2026-12-31"},
            headers=_auth(token),
        )
        self._assign(client, token, group_id, second, "2027-01-01")

        rows = client.get(
            f"/groups/{group_id}/teachers", headers=_auth(token),
        ).json()
        assert len(rows) == 2
        by_teacher = {r["teacher_id"]: r for r in rows}
        assert by_teacher[first]["effective_to"] == "2026-12-31"
        assert by_teacher[second]["effective_to"] is None

    def test_closing_an_already_closed_interval_is_400(self, ctx):
        """History is not re-closed."""
        client, _engine, token, group_id, first, _second = ctx
        created = self._assign(
            client, token, group_id, first, "2026-09-01",
            effective_to="2026-12-31",
        )
        resp = client.post(
            f"/groups/{group_id}/teachers/{created['id']}/end",
            json={"effective_to": "2027-01-31"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text
        assert "closed" in resp.json()["message"].lower()

    def test_there_is_no_delete_route(self, ctx):
        """GOV-11 §4.1 — enforced by the ABSENCE of a route.

        Not by a guard inside a DELETE handler: a guard can be relaxed later,
        a missing route cannot be relaxed by accident. On the collection path
        that shows up as 405 (the path exists, the method does not); on the
        item path as 404 (no such route exists at all, only ``/end``).
        """
        client, _engine, token, group_id, first, _second = ctx
        created = self._assign(client, token, group_id, first, "2026-09-01")
        assert client.delete(
            f"/groups/{group_id}/teachers", headers=_auth(token),
        ).status_code == 405
        assert client.delete(
            f"/groups/{group_id}/teachers/{created['id']}",
            headers=_auth(token),
        ).status_code == 404
        # And the row is still there: nothing above deleted anything.
        assert len(client.get(
            f"/groups/{group_id}/teachers", headers=_auth(token),
        ).json()) == 1

    def test_no_delete_method_is_declared_for_this_slice(self):
        """Read it off the schema, not off a request: no ACT-28 path has one."""
        paths = app.openapi()["paths"]
        for path in (
            "/groups/{group_id}/teachers",
            "/groups/{group_id}/teachers/{assignment_id}/end",
            "/teachers/{teacher_id}/groups",
        ):
            assert path in paths, f"missing route: {path}"
            assert "delete" not in paths[path], f"DELETE declared on {path}"

    def test_ending_an_unknown_assignment_is_404(self, ctx):
        client, _engine, token, group_id, _first, _second = ctx
        resp = client.post(
            f"/groups/{group_id}/teachers/no-such-assignment/end",
            json={"effective_to": "2026-12-31"},
            headers=_auth(token),
        )
        assert resp.status_code == 404, resp.text


class TestSingleActivePrimary:
    """R12 — one active PRIMARY per group per effective time. The ONLY
    conflict rule in this slice (GOV-11 §4.2): no other invented rule may
    reject a write."""

    @pytest.fixture
    def ctx(self, client, test_engine):
        _seed_refs(test_engine)
        token = _coord(client, test_engine)
        first = _seed_teacher(test_engine, "teacher-1")
        second = _seed_teacher(
            test_engine, "teacher-2", employee_code="EMP-002",
            first_name="Karim", last_name="Haddad",
        )
        group_id = _make_group(client, token)
        client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": first, "effective_from": "2026-09-01"},
            headers=_auth(token),
        )
        return client, token, group_id, first, second

    def test_overlapping_primary_is_409(self, ctx):
        client, token, group_id, _first, second = ctx
        resp = client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": second, "effective_from": "2026-10-01",
                  "role": "PRIMARY"},
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text
        assert "PRIMARY" in resp.json()["message"]

    def test_co_teacher_and_substitute_coexist_with_the_primary(self, ctx):
        """R3 — CO_TEACHER and SUBSTITUTE are not competing for the same slot."""
        client, token, group_id, _first, second = ctx
        for role in ("CO_TEACHER", "SUBSTITUTE"):
            resp = client.post(
                f"/groups/{group_id}/teachers",
                json={"teacher_id": second, "effective_from": "2026-10-01",
                      "role": role},
                headers=_auth(token),
            )
            assert resp.status_code == 201, (role, resp.text)
        rows = client.get(
            f"/groups/{group_id}/teachers", headers=_auth(token),
        ).json()
        assert sorted(r["role"] for r in rows) == [
            "CO_TEACHER", "PRIMARY", "SUBSTITUTE",
        ]

    def test_a_new_primary_after_the_first_is_closed_is_allowed(self, ctx):
        """The intended coordinator workflow: close, then assign."""
        client, token, group_id, _first, second = ctx
        current = client.get(
            f"/groups/{group_id}/teachers", headers=_auth(token),
        ).json()[0]
        assert client.post(
            f"/groups/{group_id}/teachers/{current['id']}/end",
            json={"effective_to": "2026-12-31"},
            headers=_auth(token),
        ).status_code == 200
        resp = client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": second, "effective_from": "2027-01-01",
                  "role": "PRIMARY"},
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text

    def test_another_group_may_have_its_own_primary(self, ctx):
        """The rule is per group, not per teacher and not per tenant."""
        client, token, group_id, first, _second = ctx
        other = _make_group(client, token, code="G-002", name="Beta")
        assert other != group_id
        resp = client.post(
            f"/groups/{other}/teachers",
            json={"teacher_id": first, "effective_from": "2026-09-01",
                  "role": "PRIMARY"},
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text


AUTHORIZED_KEYS = {
    "id", "school_id", "group_id", "teacher_id", "role",
    "effective_from", "effective_to", "notes", "created_at", "updated_at",
}


class TestNoCompensationIsExposed:
    """The plan's explicit requirement: T-8 records a live defect where any
    holder of ``teachers.view`` can read ``teachers.salary``. GD-6 (who may see
    compensation) is unruled, so this new surface carries none of it — and no
    ``version`` either (ADR-028 P4 / TI-5)."""

    @pytest.fixture
    def ctx(self, client, test_engine):
        _seed_refs(test_engine)
        token = _coord(client, test_engine)
        # The teacher HAS a salary: absence in the response must come from the
        # schema, not from an empty fixture.
        teacher_id = _seed_teacher(test_engine, "teacher-1", salary="48000.00")
        group_id = _make_group(client, token)
        return client, test_engine, token, group_id, teacher_id

    def test_the_seeded_teacher_really_has_a_salary(self, ctx):
        _client, engine, _token, _group_id, teacher_id = ctx
        with engine.connect() as conn:
            salary = conn.execute(
                text("SELECT salary FROM teachers WHERE id = :i"),
                {"i": teacher_id},
            ).scalar_one()
        assert salary is not None and str(salary).startswith("48000")

    def test_no_forbidden_key_on_any_response_of_this_slice(self, ctx):
        client, _engine, token, group_id, teacher_id = ctx
        created = client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": "2026-09-01"},
            headers=_auth(token),
        )
        assert created.status_code == 201, created.text
        _assert_no_forbidden_keys(created.json())
        _assert_no_forbidden_keys(
            client.get(
                f"/groups/{group_id}/teachers", headers=_auth(token),
            ).json()
        )
        _assert_no_forbidden_keys(
            client.get(
                f"/teachers/{teacher_id}/groups", headers=_auth(token),
            ).json()
        )
        ended = client.post(
            f"/groups/{group_id}/teachers/{created.json()['id']}/end",
            json={"effective_to": "2026-12-31"},
            headers=_auth(token),
        )
        assert ended.status_code == 200, ended.text
        _assert_no_forbidden_keys(ended.json())

    def test_the_payload_is_exactly_the_authorized_key_set(self, ctx):
        """An allow-list, so a future additive field cannot slip in unnoticed."""
        client, _engine, token, group_id, teacher_id = ctx
        body = client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": "2026-09-01"},
            headers=_auth(token),
        ).json()
        assert set(body) == AUTHORIZED_KEYS

    def test_no_teacher_name_is_resolved_server_side(self, ctx):
        """GOV-11 §4.4 / P-06 — name resolution is the client's job behind
        ``teachers.view``. Resolving it here would widen teacher reads to every
        holder of ``groups.view`` and overturn R8."""
        client, _engine, token, group_id, teacher_id = ctx
        body = client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": "2026-09-01"},
            headers=_auth(token),
        ).json()
        for key in ("teacher_name", "teacher", "first_name", "last_name",
                    "employee_code", "group_name", "group_code"):
            assert key not in body

    def test_unknown_request_fields_are_refused(self, ctx):
        """``extra="forbid"`` — a compensation field cannot be smuggled in."""
        client, _engine, token, group_id, teacher_id = ctx
        resp = client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": "2026-09-01",
                  "salary": "1000.00"},
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text


class TestTenantIsolation:
    """ID-008A F4 / R14 — cross-tenant is 403, missing is 404."""

    @pytest.fixture
    def ctx(self, client, test_engine):
        _seed_refs(test_engine, TENANT_A)
        _seed_refs(test_engine, TENANT_B)
        token_a = _coord(client, test_engine, TENANT_A)
        token_b = _coord(
            client, test_engine, TENANT_B, email="coord-b@example.com",
        )
        teacher_a = _seed_teacher(test_engine, "teacher-a", TENANT_A)
        teacher_b = _seed_teacher(
            test_engine, "teacher-b", TENANT_B, employee_code="EMP-B01",
            first_name="Yacine", last_name="Bouzid",
        )
        group_a = _make_group(client, token_a)
        group_b = _make_group(
            client, token_b, subject_id="subject-b",
            program_id="program-b", level_id="level-b",
        )
        return {
            "client": client, "engine": test_engine,
            "token_a": token_a, "token_b": token_b,
            "teacher_a": teacher_a, "teacher_b": teacher_b,
            "group_a": group_a, "group_b": group_b,
        }

    def test_reading_another_tenants_group_is_403(self, ctx):
        resp = ctx["client"].get(
            f"/groups/{ctx['group_b']}/teachers",
            headers=_auth(ctx["token_a"]),
        )
        assert resp.status_code == 403, resp.text

    def test_a_group_that_does_not_exist_is_404(self, ctx):
        resp = ctx["client"].get(
            "/groups/no-such-group/teachers", headers=_auth(ctx["token_a"]),
        )
        assert resp.status_code == 404, resp.text

    def test_writing_into_another_tenants_group_is_403(self, ctx):
        resp = ctx["client"].post(
            f"/groups/{ctx['group_b']}/teachers",
            json={"teacher_id": ctx["teacher_a"],
                  "effective_from": "2026-09-01"},
            headers=_auth(ctx["token_a"]),
        )
        assert resp.status_code == 403, resp.text

    def test_reading_another_tenants_teacher_is_403(self, ctx):
        resp = ctx["client"].get(
            f"/teachers/{ctx['teacher_b']}/groups",
            headers=_auth(ctx["token_a"]),
        )
        assert resp.status_code == 403, resp.text
        missing = ctx["client"].get(
            "/teachers/no-such-teacher/groups",
            headers=_auth(ctx["token_a"]),
        )
        assert missing.status_code == 404, missing.text

    def test_a_teacher_from_another_tenant_cannot_be_assigned(self, ctx):
        """R13/R14 — the reference probe refuses, and refuses as 404 so the
        caller learns nothing about the other tenant's roster."""
        resp = ctx["client"].post(
            f"/groups/{ctx['group_a']}/teachers",
            json={"teacher_id": ctx["teacher_b"],
                  "effective_from": "2026-09-01"},
            headers=_auth(ctx["token_a"]),
        )
        assert resp.status_code == 404, resp.text

    def test_lists_are_tenant_scoped(self, ctx):
        client = ctx["client"]
        for token, group, teacher in (
            (ctx["token_a"], ctx["group_a"], ctx["teacher_a"]),
            (ctx["token_b"], ctx["group_b"], ctx["teacher_b"]),
        ):
            assert client.post(
                f"/groups/{group}/teachers",
                json={"teacher_id": teacher,
                      "effective_from": "2026-09-01"},
                headers=_auth(token),
            ).status_code == 201
        rows_a = client.get(
            f"/groups/{ctx['group_a']}/teachers",
            headers=_auth(ctx["token_a"]),
        ).json()
        assert [r["teacher_id"] for r in rows_a] == [ctx["teacher_a"]]
        assert all(r["school_id"] == TENANT_A for r in rows_a)

    def test_ending_an_assignment_through_the_wrong_group_is_404(self, ctx):
        """The group owns the assignment (BD-005), so the pair must agree."""
        client = ctx["client"]
        other = _make_group(client, ctx["token_a"], code="G-002", name="Beta")
        created = client.post(
            f"/groups/{ctx['group_a']}/teachers",
            json={"teacher_id": ctx["teacher_a"],
                  "effective_from": "2026-09-01"},
            headers=_auth(ctx["token_a"]),
        )
        assert created.status_code == 201, created.text
        resp = client.post(
            f"/groups/{other}/teachers/{created.json()['id']}/end",
            json={"effective_to": "2026-12-31"},
            headers=_auth(ctx["token_a"]),
        )
        assert resp.status_code == 404, resp.text

    def test_ending_another_tenants_assignment_is_403_on_the_group(self, ctx):
        client = ctx["client"]
        created = client.post(
            f"/groups/{ctx['group_b']}/teachers",
            json={"teacher_id": ctx["teacher_b"],
                  "effective_from": "2026-09-01"},
            headers=_auth(ctx["token_b"]),
        )
        assert created.status_code == 201, created.text
        resp = client.post(
            f"/groups/{ctx['group_b']}/teachers/{created.json()['id']}/end",
            json={"effective_to": "2026-12-31"},
            headers=_auth(ctx["token_a"]),
        )
        assert resp.status_code == 403, resp.text


def _row_counts(engine) -> dict[str, int]:
    counts: dict[str, int] = {}
    with engine.connect() as conn:
        for table in Base.metadata.sorted_tables:
            counts[table.name] = conn.execute(
                text(f"SELECT COUNT(*) FROM {table.name}")
            ).scalar_one()
        for table in (
            group_teacher_assignment_table, teacher_subject_capability_table,
        ):
            counts[table.name] = conn.execute(
                text(f"SELECT COUNT(*) FROM {table.name}")
            ).scalar_one()
    return counts


class TestWriteScope:
    """R5/R6 — an assignment writes ONE table.

    The teacher fields the schedule keeps are operational snapshots, not
    derivations of this relation, and nothing here recomputes them. There is no
    lesson/class teacher column in the schema today, so what this pins is the
    stronger and actually checkable claim: the whole write touches only
    ``group_teacher_assignment``, and ``learning_sessions`` in particular is
    left alone.
    """

    @pytest.fixture
    def ctx(self, client, test_engine):
        _seed_refs(test_engine)
        token = _coord(client, test_engine)
        teacher_id = _seed_teacher(test_engine, "teacher-1")
        group_id = _make_group(client, token)
        return client, test_engine, token, group_id, teacher_id

    def _seed_lesson(self, engine, group_id: str) -> str:
        from app.models.learning_session import LearningSession

        with Session(engine) as session:
            row = LearningSession(
                id="lesson-1", school_id=TENANT_A, tenant_id=TENANT_A,
                version=1, group_id=group_id,
                starts_at=datetime(2026, 9, 1, 8, 0, tzinfo=timezone.utc),
                duration_minutes=60, room="A1", lesson="Intro",
            )
            session.add(row)
            session.commit()
        return "lesson-1"

    def test_assign_touches_only_its_own_table(self, ctx):
        client, engine, token, group_id, teacher_id = ctx
        self._seed_lesson(engine, group_id)
        before = _row_counts(engine)
        resp = client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": "2026-09-01"},
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        after = _row_counts(engine)
        changed = {k for k in after if after[k] != before[k]}
        assert changed == {"group_teacher_assignment"}, changed

    def test_end_touches_only_its_own_table(self, ctx):
        client, engine, token, group_id, teacher_id = ctx
        created = client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": "2026-09-01"},
            headers=_auth(token),
        ).json()
        lesson_id = self._seed_lesson(engine, group_id)
        before = _row_counts(engine)
        with engine.connect() as conn:
            lesson_before = dict(conn.execute(
                text("SELECT * FROM learning_sessions WHERE id = :i"),
                {"i": lesson_id},
            ).mappings().one())
        assert client.post(
            f"/groups/{group_id}/teachers/{created['id']}/end",
            json={"effective_to": "2026-12-31"},
            headers=_auth(token),
        ).status_code == 200
        assert _row_counts(engine) == before  # a close adds no row
        with engine.connect() as conn:
            lesson_after = dict(conn.execute(
                text("SELECT * FROM learning_sessions WHERE id = :i"),
                {"i": lesson_id},
            ).mappings().one())
        assert lesson_after == lesson_before

    def test_the_teacher_record_is_not_modified(self, ctx):
        """The assignment is a Group-owned relation; it writes no Teacher field
        (RT-1: the Teacher aggregate is not this act's to change)."""
        client, engine, token, group_id, teacher_id = ctx
        with engine.connect() as conn:
            before = dict(conn.execute(
                text("SELECT * FROM teachers WHERE id = :i"),
                {"i": teacher_id},
            ).mappings().one())
        client.post(
            f"/groups/{group_id}/teachers",
            json={"teacher_id": teacher_id, "effective_from": "2026-09-01"},
            headers=_auth(token),
        )
        with engine.connect() as conn:
            after = dict(conn.execute(
                text("SELECT * FROM teachers WHERE id = :i"),
                {"i": teacher_id},
            ).mappings().one())
        assert after == before


class TestPilotPagination:
    """ADR-043 — ``limit``/``offset`` on both reads, defaults kept."""

    @pytest.fixture
    def ctx(self, client, test_engine):
        _seed_refs(test_engine)
        token = _coord(client, test_engine)
        teacher_id = _seed_teacher(test_engine, "teacher-1")
        group_id = _make_group(client, token)
        for index in range(3):
            resp = client.post(
                f"/groups/{group_id}/teachers",
                json={"teacher_id": teacher_id,
                      "effective_from": f"202{6 + index}-09-01",
                      "role": "CO_TEACHER"},
                headers=_auth(token),
            )
            assert resp.status_code == 201, resp.text
        return client, token, group_id, teacher_id

    def test_limit_and_offset_slice_the_group_read(self, ctx):
        client, token, group_id, _teacher_id = ctx
        allrows = client.get(
            f"/groups/{group_id}/teachers", headers=_auth(token),
        ).json()
        assert len(allrows) == 3
        page = client.get(
            f"/groups/{group_id}/teachers?limit=2&offset=1",
            headers=_auth(token),
        )
        assert page.status_code == 200, page.text
        assert [r["id"] for r in page.json()] == [r["id"] for r in allrows[1:3]]

    def test_limit_and_offset_slice_the_teacher_read(self, ctx):
        client, token, _group_id, teacher_id = ctx
        page = client.get(
            f"/teachers/{teacher_id}/groups?limit=1", headers=_auth(token),
        )
        assert page.status_code == 200, page.text
        assert len(page.json()) == 1

    def test_out_of_range_paging_values_are_rejected(self, ctx):
        client, token, group_id, _teacher_id = ctx
        assert client.get(
            f"/groups/{group_id}/teachers?limit=0", headers=_auth(token),
        ).status_code == 422
        assert client.get(
            f"/groups/{group_id}/teachers?limit=101", headers=_auth(token),
        ).status_code == 422
        assert client.get(
            f"/groups/{group_id}/teachers?offset=-1", headers=_auth(token),
        ).status_code == 422
