"""BCMP-004 (Program BC) — programs API end-to-end tests (ADR-031 §5/§10).

Covers (legacy surface preserved verbatim — 5 endpoints / no version in
payloads / same permission codes): authorization gates (programs.view/
create/update/delete), tenant isolation (403 cross-tenant, scoped lists,
scoped delete), boolean is_active lifecycle (plain PUT field — no status
enum, no transitions), per-tenant code uniqueness (409, per-school),
delete guard R-3 (409 referenced), and migration parity for the additive
tenant_id/version columns.

ACT-23 adds ``TestProgramRequiresPlacementTestFlag``: the one column ADR-033
§20.8 releases, written with ``programs.update`` and read with
``programs.view`` — zero new endpoints and zero new permission codes (§20.9).

R-2.2 adds ``TestProgramSubjectReference``: the authoritative Subject → Program
reference (``subject_id``), an ADR-036 R-4 reference-only anchor. Same five
routes, same four permission codes, no Subject payload nested in a Program —
existence and same-tenant ownership are validated at the application boundary,
never lifecycle, so an inactive Subject stays referenceable for historical and
edit contexts.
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

PROGRAM_PAYLOAD = {"code": "P-001", "name": "Alpha", "description": None}


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_programs_api.db"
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

ADMIN_CODES = (
    "programs.view", "programs.create", "programs.update", "programs.delete",
)


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


class TestProgramsAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/programs").status_code == 401
        assert client.post("/programs", json=PROGRAM_PAYLOAD).status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        assert client.get("/programs", headers=_auth(token)).status_code == 403

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "reader@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("programs.view",),
        )
        token = _switch(
            client, _login(client, "reader@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 403

    def test_requires_update_permission(self, client, test_engine):
        _provision_user(
            test_engine, "creator@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("programs.view", "programs.create"),
        )
        token = _switch(
            client, _login(client, "creator@example.com", "password1"), SCHOOL_A,
        )
        pid = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token)).json()["id"]
        resp = client.put(
            f"/programs/{pid}", json={"name": "X"}, headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_requires_delete_permission(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        pid = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token)).json()["id"]
        _provision_user(
            test_engine, "viewer2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("programs.view",),
        )
        vt = _switch(
            client, _login(client, "viewer2@example.com", "password1"), SCHOOL_A,
        )
        resp = client.delete(f"/programs/{pid}", headers=_auth(vt))
        assert resp.status_code == 403


class TestProgramsCrud:
    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        return client, token

    def test_create_and_get(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["school_id"] == SCHOOL_A
        assert body["code"] == "P-001"
        assert body["is_active"] is True
        pid = body["id"]
        got = client.get(f"/programs/{pid}", headers=_auth(token))
        assert got.status_code == 200
        assert got.json()["name"] == "Alpha"

    def test_list_scoped(self, admin_ctx):
        client, token = admin_ctx
        client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token))
        client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "code": "P-002", "name": "Beta"},
            headers=_auth(token),
        )
        resp = client.get("/programs", headers=_auth(token))
        assert resp.status_code == 200
        assert [p["code"] for p in resp.json()] == ["P-001", "P-002"]

    def test_update_details_and_is_active_toggle(self, admin_ctx):
        client, token = admin_ctx
        pid = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token)).json()["id"]
        resp = client.put(
            f"/programs/{pid}",
            json={"name": "Alpha Plus", "is_active": False},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["name"] == "Alpha Plus"
        assert body["is_active"] is False

    def test_duplicate_code_409(self, admin_ctx):
        client, token = admin_ctx
        client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token))
        resp = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 409, resp.text

    def test_update_duplicate_code_409(self, admin_ctx):
        client, token = admin_ctx
        client.post("/programs",
                    json={**PROGRAM_PAYLOAD, "code": "P-001"}, headers=_auth(token))
        pid = client.post("/programs",
                          json={**PROGRAM_PAYLOAD, "code": "P-002"}, headers=_auth(token)).json()["id"]
        resp = client.put(
            f"/programs/{pid}", json={"code": "P-001"}, headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_delete_unreferenced_204_then_404(self, admin_ctx):
        client, token = admin_ctx
        pid = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token)).json()["id"]
        resp = client.delete(f"/programs/{pid}", headers=_auth(token))
        assert resp.status_code == 204, resp.text
        assert client.get(f"/programs/{pid}", headers=_auth(token)).status_code == 404

    def test_delete_referenced_by_curriculum_409(self, admin_ctx, test_engine):
        client, token = admin_ctx
        pid = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token)).json()["id"]
        with test_engine.begin() as conn:
            # ADR-044 Phase 1 (Q2): levels reference curricula — the program
            # delete guard now fires on curricula (Program → Curriculum → Level).
            conn.execute(
                text(
                    "INSERT INTO curricula (id, school_id, program_id, code, name, "
                    "display_order, is_active, created_at, updated_at, tenant_id, "
                    "version) VALUES ('cur-1', :tid, :pid, 'CUR', 'C', 1, 1, "
                    "'2026-01-01 00:00:00', '2026-01-01 00:00:00', :tid, 1)"
                ),
                {"tid": SCHOOL_A, "pid": pid},
            )
        resp = client.delete(f"/programs/{pid}", headers=_auth(token))
        assert resp.status_code == 409, resp.text

    def test_unknown_program_404(self, admin_ctx):
        client, token = admin_ctx
        resp = client.get("/programs/nope", headers=_auth(token))
        assert resp.status_code == 404

    def test_create_with_explicit_order_and_inactive(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "display_order": 3, "is_active": False},
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["display_order"] == 3
        assert body["is_active"] is False


class TestProgramRequiresPlacementTestFlag:
    """ACT-23 — ``requires_placement_test`` at the API boundary.

    ADR-033 §20.8 (Amendment A2) releases exactly one Program column; §20.9
    assigns it ``programs.update`` to write and ``programs.view`` to read, with
    **zero new permission codes**. The endpoint count, the URLs and the error
    map are all unchanged — the flag is a plain field on the existing bodies.
    """

    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        return client, token

    def test_create_defaults_the_flag_to_false(self, admin_ctx):
        """Plan ACT-23 field 12 / field 15: a client that says nothing creates
        exactly what it created before ACT-23 — a program requiring nothing."""
        client, token = admin_ctx
        resp = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 201, resp.text
        assert resp.json()["requires_placement_test"] is False

    def test_create_with_the_flag_set(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "requires_placement_test": True},
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["requires_placement_test"] is True
        # Readable on GET and in the list — §20.9's ``programs.view`` half.
        got = client.get(f"/programs/{body['id']}", headers=_auth(token))
        assert got.status_code == 200
        assert got.json()["requires_placement_test"] is True
        listed = client.get("/programs", headers=_auth(token)).json()
        assert [p["requires_placement_test"] for p in listed] == [True]

    def test_put_sets_and_clears_the_flag(self, admin_ctx):
        client, token = admin_ctx
        pid = client.post(
            "/programs", json=PROGRAM_PAYLOAD, headers=_auth(token),
        ).json()["id"]

        turned_on = client.put(
            f"/programs/{pid}",
            json={"requires_placement_test": True},
            headers=_auth(token),
        )
        assert turned_on.status_code == 200, turned_on.text
        assert turned_on.json()["requires_placement_test"] is True

        turned_off = client.put(
            f"/programs/{pid}",
            json={"requires_placement_test": False},
            headers=_auth(token),
        )
        assert turned_off.status_code == 200, turned_off.text
        assert turned_off.json()["requires_placement_test"] is False

    def test_put_without_the_field_leaves_it_untouched(self, admin_ctx):
        """The router forwards only ``exclude_unset`` keys, so a legacy client
        that never heard of the flag cannot clear it by omission."""
        client, token = admin_ctx
        pid = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "requires_placement_test": True},
            headers=_auth(token),
        ).json()["id"]
        resp = client.put(
            f"/programs/{pid}", json={"name": "Alpha Plus"}, headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["name"] == "Alpha Plus"
        assert resp.json()["requires_placement_test"] is True

    def test_setting_the_flag_needs_programs_update(self, client, test_engine):
        """§20.9: the write code is ``programs.update`` and no new code is
        introduced. A creator without it is refused, exactly as for any other
        field on the same PUT."""
        _provision_user(
            test_engine, "creator2@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("programs.view", "programs.create"),
        )
        token = _switch(
            client, _login(client, "creator2@example.com", "password1"), SCHOOL_A,
        )
        pid = client.post(
            "/programs", json=PROGRAM_PAYLOAD, headers=_auth(token),
        ).json()["id"]
        resp = client.put(
            f"/programs/{pid}",
            json={"requires_placement_test": True},
            headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_reading_the_flag_needs_programs_view(self, client, test_engine):
        _provision_user(
            test_engine, "nobody@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "nobody@example.com", "password1"), SCHOOL_A,
        )
        assert client.get("/programs", headers=_auth(token)).status_code == 403

    def test_the_response_exposes_the_flag_but_not_the_version(self, admin_ctx):
        """ADR-028 P4 / ADR-031 §10: the released column is exposed, the
        ConcurrencyToken is not. R-2.2 adds exactly one further key,
        ``subject_id``; the ConcurrencyToken is still absent."""
        client, token = admin_ctx
        body = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "requires_placement_test": True},
            headers=_auth(token),
        ).json()
        assert set(body) == {
            "id", "school_id", "code", "name", "description",
            "display_order", "is_active", "requires_placement_test",
            "subject_id",
            "created_at", "updated_at",
        }
        assert "version" not in body

    def test_the_flag_gates_nothing_on_this_surface(self, admin_ctx):
        """Plan ACT-23 field 12: "the flag alone gates nothing yet, since the
        gate is ACT-25". A program that requires a placement test still
        deactivates and still deletes — §20.7 puts the only authorized gate on
        Admission's own ``Confirm`` command."""
        client, token = admin_ctx
        pid = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "requires_placement_test": True},
            headers=_auth(token),
        ).json()["id"]
        deactivated = client.put(
            f"/programs/{pid}", json={"is_active": False}, headers=_auth(token),
        )
        assert deactivated.status_code == 200, deactivated.text
        assert deactivated.json()["is_active"] is False
        assert deactivated.json()["requires_placement_test"] is True
        assert client.delete(
            f"/programs/{pid}", headers=_auth(token),
        ).status_code == 204

    def test_no_placement_policy_field_is_accepted_as_a_program_field(
        self, admin_ctx,
    ):
        """§20.8: the released list is complete — "A placement term absent from
        it is still forbidden". Unknown body keys are ignored by the schema
        rather than stored, so the assertion is that none of them appears on the
        response or changes the flag."""
        client, token = admin_ctx
        pid = client.post(
            "/programs",
            json={
                **PROGRAM_PAYLOAD,
                "placement_policy": {"bands": [1, 2]},
                "placement_score": 80,
                "placement_band": "B1",
                "placement_grade": "A",
                "placement_fee": 500,
                "recommended_level_id": "lvl-1",
            },
            headers=_auth(token),
        ).json()
        assert pid["requires_placement_test"] is False
        for forbidden in (
            "placement_policy", "placement_score", "placement_band",
            "placement_grade", "placement_fee", "recommended_level_id",
        ):
            assert forbidden not in pid, forbidden


class TestProgramsTenantIsolation:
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
        return client, token_a, token_b

    def test_cross_tenant_get_403(self, two_tenants):
        client, token_a, token_b = two_tenants
        pid = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token_a)).json()["id"]
        resp = client.get(f"/programs/{pid}", headers=_auth(token_b))
        assert resp.status_code == 403, resp.text

    def test_cross_tenant_list_scoped(self, two_tenants):
        client, token_a, token_b = two_tenants
        client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token_a))
        client.post(
            "/programs", json={**PROGRAM_PAYLOAD, "code": "P-002"}, headers=_auth(token_b),
        )
        list_a = client.get("/programs", headers=_auth(token_a)).json()
        list_b = client.get("/programs", headers=_auth(token_b)).json()
        assert [p["code"] for p in list_a] == ["P-001"]
        assert [p["code"] for p in list_b] == ["P-002"]

    def test_cross_tenant_delete_403(self, two_tenants):
        client, token_a, token_b = two_tenants
        pid = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token_a)).json()["id"]
        resp = client.delete(f"/programs/{pid}", headers=_auth(token_b))
        assert resp.status_code == 403, resp.text

    def test_same_code_different_tenant_allowed(self, two_tenants):
        client, token_a, token_b = two_tenants
        a = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token_a))
        b = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token_b))
        assert a.status_code == 201 and b.status_code == 201
        assert a.json()["id"] != b.json()["id"]


def _switch(client, token: str, tenant_id: str) -> str:
    resp = client.post(
        "/api/v1/tenants/switch",
        json={"tenant_id": tenant_id},
        headers=_auth(token),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _seed_subject(
    engine,
    *,
    subject_id: str,
    tenant_id: str,
    code: str,
    name: str,
    token: str | None = None,
    is_active: bool = True,
) -> str:
    """Insert one Subject row directly.

    R-2.2 reads Subjects through the frozen legacy ``SubjectRepository`` and
    adds no Subject-writing command to this surface, so the reference target is
    seeded at the table. ``schools`` is created on demand because
    ``subjects.school_id`` is a real FK and this engine runs with
    ``PRAGMA foreign_keys=ON``.
    """
    from app.models.school import School
    from app.models.subject import Subject

    session = Session(engine)
    try:
        if session.get(School, tenant_id) is None:
            session.add(
                School(id=tenant_id, name=f"School {tenant_id}", code=tenant_id),
            )
            session.flush()
        session.add(
            Subject(
                id=subject_id,
                school_id=tenant_id,
                tenant_id=tenant_id,
                version=1,
                code=code,
                name=name,
                token=token,
                is_active=is_active,
            ),
        )
        session.commit()
    finally:
        session.close()
    return subject_id


class TestProgramSubjectReference:
    """R-2.2 — the authoritative Subject → Program reference at the API.

    PA-01 established that the intended product relationship is
    ``Subject 1 ─── * Program`` and that the implementation did not provide it
    authoritatively. The repair is one nullable reference column on ``programs``
    (migration ``t3c4d5e6f7a8``) surfaced as ``subject_id`` on the bodies that
    already exist: still five routes, still the four ``programs.*`` permission
    codes, still no Subject payload nested inside a Program.

    ADR-036 R-4 reference-only anchor contract: nullable id, same-tenant
    existence validated at the application boundary, no embedding, no cascade.
    """

    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        return client, token

    def test_create_defaults_the_reference_to_null(self, admin_ctx):
        """A client that says nothing creates exactly what it created before
        R-2.2 — a Program whose Subject is *not recorded*, which is a
        first-class value and not a defect to be filled in by guesswork."""
        client, token = admin_ctx
        resp = client.post("/programs", json=PROGRAM_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 201, resp.text
        assert resp.json()["subject_id"] is None

    def test_create_with_a_subject_reference(self, admin_ctx, test_engine):
        client, token = admin_ctx
        _seed_subject(
            test_engine, subject_id="subj-en", tenant_id=SCHOOL_A,
            code="Eng", name="ENGLISH", token="EN",
        )
        resp = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "subject_id": "subj-en"},
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        assert resp.json()["subject_id"] == "subj-en"

    def test_the_reference_round_trips_through_get_and_list(
        self, admin_ctx, test_engine,
    ):
        """DB → repository → mapper → DTO → API: the same id comes back on all
        three read paths, with no coercion of NULL to an empty string."""
        client, token = admin_ctx
        _seed_subject(
            test_engine, subject_id="subj-fr", tenant_id=SCHOOL_A,
            code="01", name="francais", token="FR",
        )
        created = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "subject_id": "subj-fr"},
            headers=_auth(token),
        ).json()
        unassigned = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "code": "P-002", "name": "Beta"},
            headers=_auth(token),
        ).json()

        got = client.get(f"/programs/{created['id']}", headers=_auth(token))
        assert got.status_code == 200, got.text
        assert got.json()["subject_id"] == "subj-fr"

        listed = client.get("/programs", headers=_auth(token))
        assert listed.status_code == 200, listed.text
        assert {p["code"]: p["subject_id"] for p in listed.json()} == {
            "P-001": "subj-fr",
            "P-002": None,
        }
        assert unassigned["subject_id"] is None

    def test_update_assigns_the_reference(self, admin_ctx, test_engine):
        client, token = admin_ctx
        _seed_subject(
            test_engine, subject_id="subj-en", tenant_id=SCHOOL_A,
            code="Eng", name="ENGLISH", token="EN",
        )
        pid = client.post(
            "/programs", json=PROGRAM_PAYLOAD, headers=_auth(token),
        ).json()["id"]
        resp = client.put(
            f"/programs/{pid}",
            json={"subject_id": "subj-en"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["subject_id"] == "subj-en"

    def test_explicit_null_retracts_the_reference(self, admin_ctx, test_engine):
        """The ``exclude_unset`` contract: sending ``null`` is a retraction, and
        it is distinguishable from omitting the key."""
        client, token = admin_ctx
        _seed_subject(
            test_engine, subject_id="subj-en", tenant_id=SCHOOL_A,
            code="Eng", name="ENGLISH", token="EN",
        )
        pid = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "subject_id": "subj-en"},
            headers=_auth(token),
        ).json()["id"]
        resp = client.put(
            f"/programs/{pid}", json={"subject_id": None}, headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["subject_id"] is None
        assert client.get(
            f"/programs/{pid}", headers=_auth(token),
        ).json()["subject_id"] is None

    def test_omitting_subject_id_leaves_the_reference_untouched(
        self, admin_ctx, test_engine,
    ):
        """An unrelated PUT must neither clear the reference nor re-validate a
        stored one — ``UpdateProgramHandler`` guards on key presence."""
        client, token = admin_ctx
        _seed_subject(
            test_engine, subject_id="subj-en", tenant_id=SCHOOL_A,
            code="Eng", name="ENGLISH", token="EN",
        )
        pid = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "subject_id": "subj-en"},
            headers=_auth(token),
        ).json()["id"]
        resp = client.put(
            f"/programs/{pid}",
            json={"name": "Alpha Plus", "display_order": 4},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["name"] == "Alpha Plus"
        assert body["display_order"] == 4
        assert body["subject_id"] == "subj-en"

    def test_unknown_subject_is_rejected_on_create(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "subject_id": "no-such-subject"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text
        assert resp.json() == {
            "code": "HTTP_ERROR",
            "message": "Subject no-such-subject not found in tenant",
        }
        assert client.get("/programs", headers=_auth(token)).json() == []

    def test_unknown_subject_is_rejected_on_update(self, admin_ctx):
        client, token = admin_ctx
        pid = client.post(
            "/programs", json=PROGRAM_PAYLOAD, headers=_auth(token),
        ).json()["id"]
        resp = client.put(
            f"/programs/{pid}",
            json={"subject_id": "no-such-subject"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text
        assert client.get(
            f"/programs/{pid}", headers=_auth(token),
        ).json()["subject_id"] is None

    def test_cross_tenant_subject_is_rejected_on_create(
        self, admin_ctx, test_engine,
    ):
        """Tenant safety: the Subject exists, but it belongs to another school.
        Existence alone is not enough — ``school_id`` must match the caller."""
        client, token = admin_ctx
        _seed_subject(
            test_engine, subject_id="subj-b", tenant_id=SCHOOL_B,
            code="Eng", name="ENGLISH", token="EN",
        )
        resp = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "subject_id": "subj-b"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text
        assert resp.json() == {
            "code": "HTTP_ERROR",
            "message": "Subject subj-b not found in tenant",
        }
        assert client.get("/programs", headers=_auth(token)).json() == []

    def test_cross_tenant_subject_is_rejected_on_update(
        self, admin_ctx, test_engine,
    ):
        client, token = admin_ctx
        _seed_subject(
            test_engine, subject_id="subj-b", tenant_id=SCHOOL_B,
            code="Eng", name="ENGLISH", token="EN",
        )
        pid = client.post(
            "/programs", json=PROGRAM_PAYLOAD, headers=_auth(token),
        ).json()["id"]
        resp = client.put(
            f"/programs/{pid}", json={"subject_id": "subj-b"}, headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text
        assert client.get(
            f"/programs/{pid}", headers=_auth(token),
        ).json()["subject_id"] is None

    def test_two_tenants_may_reference_their_own_same_named_subject(
        self, client, test_engine,
    ):
        """Each school's Program points at that school's own Subject — the same
        canonical Subject name in two tenants yields two distinct references."""
        _seed_subject(
            test_engine, subject_id="subj-a-en", tenant_id=SCHOOL_A,
            code="Eng", name="ENGLISH", token="EN",
        )
        _seed_subject(
            test_engine, subject_id="subj-b-en", tenant_id=SCHOOL_B,
            code="Eng", name="ENGLISH", token="EN",
        )
        for email, tenant in (
            ("admin-a@example.com", SCHOOL_A), ("admin-b@example.com", SCHOOL_B),
        ):
            _provision_user(
                test_engine, email, "password1",
                tenant_id=tenant, permission_codes=ADMIN_CODES,
            )
        token_a = _switch(
            client, _login(client, "admin-a@example.com", "password1"), SCHOOL_A,
        )
        token_b = _switch(
            client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B,
        )
        a = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "subject_id": "subj-a-en"},
            headers=_auth(token_a),
        )
        b = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "subject_id": "subj-b-en"},
            headers=_auth(token_b),
        )
        assert (a.status_code, b.status_code) == (201, 201), (a.text, b.text)
        assert a.json()["subject_id"] == "subj-a-en"
        assert b.json()["subject_id"] == "subj-b-en"

    def test_a_deactivated_subject_is_still_a_valid_reference_target(
        self, admin_ctx, test_engine,
    ):
        """R-2.3 boundary. The application boundary validates *existence and
        tenant*, never lifecycle: an inactive Subject stays referenceable so
        historical and edit contexts remain representable. Filtering inactive
        records happens at the point of *offering* (creation selectors), which
        is a presentation concern — not a new rejection here.
        """
        client, token = admin_ctx
        _seed_subject(
            test_engine, subject_id="subj-math", tenant_id=SCHOOL_A,
            code="MATH", name="Mathematics", token=None, is_active=False,
        )
        resp = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "subject_id": "subj-math"},
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        assert resp.json()["subject_id"] == "subj-math"

    def test_a_deactivated_program_keeps_its_reference(
        self, admin_ctx, test_engine,
    ):
        """"Do not hide historical records globally": deactivating a Program
        neither clears nor hides its Subject reference, and ``list_programs``
        still returns it."""
        client, token = admin_ctx
        _seed_subject(
            test_engine, subject_id="subj-en", tenant_id=SCHOOL_A,
            code="Eng", name="ENGLISH", token="EN",
        )
        pid = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "subject_id": "subj-en"},
            headers=_auth(token),
        ).json()["id"]
        deactivated = client.put(
            f"/programs/{pid}", json={"is_active": False}, headers=_auth(token),
        )
        assert deactivated.status_code == 200, deactivated.text
        assert deactivated.json()["is_active"] is False
        assert deactivated.json()["subject_id"] == "subj-en"
        assert [
            (p["code"], p["is_active"], p["subject_id"])
            for p in client.get("/programs", headers=_auth(token)).json()
        ] == [("P-001", False, "subj-en")]

    def test_the_reference_is_an_id_only_with_no_subject_payload_nested(
        self, admin_ctx, test_engine,
    ):
        """ADR-036 R-4: reference, not embedding. The Program body carries the
        id and nothing else about the Subject — no code, no name, no token, no
        nested object — and still no ConcurrencyToken."""
        client, token = admin_ctx
        _seed_subject(
            test_engine, subject_id="subj-en", tenant_id=SCHOOL_A,
            code="Eng", name="ENGLISH", token="EN",
        )
        pid = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "subject_id": "subj-en"},
            headers=_auth(token),
        ).json()["id"]
        body = client.get(
            f"/programs/{pid}", headers=_auth(token),
        ).json()
        assert set(body) == {
            "id", "school_id", "code", "name", "description",
            "display_order", "is_active", "requires_placement_test",
            "subject_id",
            "created_at", "updated_at",
        }
        assert body["subject_id"] == "subj-en"
        assert "version" not in body

    def test_the_reference_does_not_change_the_delete_guard(
        self, admin_ctx, test_engine,
    ):
        """``REFERENCE_TABLES`` is untouched by R-2.2: ``subject_id`` points
        *out of* the Program, so it is not a reason to refuse a delete."""
        client, token = admin_ctx
        _seed_subject(
            test_engine, subject_id="subj-en", tenant_id=SCHOOL_A,
            code="Eng", name="ENGLISH", token="EN",
        )
        pid = client.post(
            "/programs",
            json={**PROGRAM_PAYLOAD, "subject_id": "subj-en"},
            headers=_auth(token),
        ).json()["id"]
        assert client.delete(
            f"/programs/{pid}", headers=_auth(token),
        ).status_code == 204