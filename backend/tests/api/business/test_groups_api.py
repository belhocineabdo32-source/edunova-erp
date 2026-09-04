"""BCMP-003 (Group BC) — groups API end-to-end tests (ADR-030 §5).

Covers: authorization gates (groups.view/create/update/delete), tenant
isolation (403 cross-tenant, scoped lists), legacy surface parity (5
endpoints), additive status-transition endpoint (POST /groups/{id}/status),
lifecycle matrix enforcement (422), delete guard (409 referenced /
PLANNING-only 422), code uniqueness (409), level↔program consistency (400),
and optimistic concurrency (version in responses).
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
SCHOOL_B = "tenant-b"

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


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_groups.db"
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


def _provision_user(
    engine,
    email: str,
    password: str,
    *,
    tenant_id: str | None = None,
    permission_codes: tuple[str, ...] = (),
) -> str:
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
            password_hash=Argon2Hasher().hash(password),
            audit_info=AuditInfo(created_at=now),
        )
        user.activate(now)
        user_repo.add(user)
        session.flush()

        if tenant_id is not None:
            role_repo = SqlAlchemyRoleRepository(session)
            role_name = f"role-{tenant_id}-{email.split('@')[0]}"
            role = role_repo.get_by_name(role_name)
            if role is None:
                role = Role.create(
                    name=role_name,
                    audit_info=AuditInfo(created_at=now),
                )
                for code in permission_codes:
                    role.add_permission(PermissionCode(value=code))
                role_repo.add(role)
                session.flush()

            assignment_repo = SqlAlchemyRoleAssignmentRepository(session)
            assignment = RoleAssignment.create(
                user_id=user.id,
                role_id=role.id,
                tenant_id=tenant_id,
                audit_info=AuditInfo(created_at=now),
            )
            assignment_repo.add(assignment)
            session.flush()

        session.commit()
        return str(user.id)
    finally:
        session.close()


def _login(client, email: str, password: str) -> str:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _switch(client, token: str, tenant_id: str) -> str:
    resp = client.post(
        "/api/v1/tenants/switch",
        json={"tenant_id": tenant_id},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _seed_refs(engine, tenant_id: str = SCHOOL_A) -> None:
    from app.models.curriculum import Curriculum
    from app.models.level import Level
    from app.models.program import Program
    from app.models.subject import Subject

    suffix = "a" if tenant_id == SCHOOL_A else "b"
    session = Session(engine)
    try:
        session.add_all(
            [
                Subject(id=f"subject-{suffix}", school_id=tenant_id,
                        code=f"SUB{suffix.upper()}", name="Math"),
                Program(id=f"program-{suffix}", school_id=tenant_id,
                        code=f"P{suffix.upper()}", name="Prog"),
                # ADR-044 Phase 1 (Q2): Level is Curriculum-scoped.
                Curriculum(id=f"curriculum-{suffix}", school_id=tenant_id,
                           tenant_id=tenant_id, version=1,
                           program_id=f"program-{suffix}",
                           code="CUR", name="Default"),
                Level(id=f"level-{suffix}", school_id=tenant_id,
                      curriculum_id=f"curriculum-{suffix}",
                      code=f"L{suffix.upper()}", name="Level One"),
            ]
        )
        session.commit()
    finally:
        session.close()


ADMIN_CODES = (
    "groups.view", "groups.create", "groups.update", "groups.delete",
)


class TestGroupsAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/groups").status_code == 401
        assert client.post("/groups", json=GROUP_PAYLOAD).status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(client, _login(client, "viewer@example.com", "password1"), SCHOOL_A)
        assert client.get("/groups", headers=_auth(token)).status_code == 403

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "reader@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("groups.view",),
        )
        token = _switch(client, _login(client, "reader@example.com", "password1"), SCHOOL_A)
        resp = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 403

    def test_requires_update_permission_for_status(self, client, test_engine):
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "creator@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("groups.view", "groups.create"),
        )
        token = _switch(client, _login(client, "creator@example.com", "password1"), SCHOOL_A)
        created = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        assert created.status_code == 201, created.text
        resp = client.post(
            f"/groups/{created.json()['id']}/status",
            json={"status": "OPEN"},
            headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_requires_delete_permission(self, client, test_engine):
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(client, _login(client, "admin@example.com", "password1"), SCHOOL_A)
        created = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        assert created.status_code == 201, created.text
        _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A
        )
        # same user has delete; test a view-only principal instead
        _provision_user(
            test_engine, "viewer2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("groups.view",),
        )
        vt = _switch(client, _login(client, "viewer2@example.com", "password1"), SCHOOL_A)
        resp = client.delete(
            f"/groups/{created.json()['id']}", headers=_auth(vt),
        )
        assert resp.status_code == 403


class TestGroupsCrud:
    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(client, _login(client, "admin@example.com", "password1"), SCHOOL_A)
        return client, token

    def test_create_and_get(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["status"] == "PLANNING"
        assert body["school_id"] == SCHOOL_A
        assert body["code"] == "G-001"
        assert body["version"] == 1
        gid = body["id"]
        got = client.get(f"/groups/{gid}", headers=_auth(token))
        assert got.status_code == 200
        assert got.json()["name"] == "Alpha"

    def test_list_scoped(self, admin_ctx):
        client, token = admin_ctx
        client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        client.post(
            "/groups",
            json={**GROUP_PAYLOAD, "code": "G-002", "name": "Beta"},
            headers=_auth(token),
        )
        resp = client.get("/groups", headers=_auth(token))
        assert resp.status_code == 200
        assert [g["code"] for g in resp.json()] == ["G-001", "G-002"]

    def test_update_details(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        resp = client.put(
            f"/groups/{gid}",
            json={"name": "Alpha Plus", "max_capacity": 25},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["name"] == "Alpha Plus"
        assert body["max_capacity"] == 25
        assert body["version"] == 2

    def test_update_status_via_put_and_transition_endpoint(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        # PUT status (legacy parity) — PLANNING -> OPEN ratified
        resp = client.put(f"/groups/{gid}", json={"status": "OPEN"}, headers=_auth(token))
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "OPEN"
        # additive endpoint — OPEN -> ACTIVE ratified
        resp = client.post(
            f"/groups/{gid}/status", json={"status": "ACTIVE"}, headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "ACTIVE"

    def test_rejected_transition_422(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        # PLANNING -> ACTIVE skips OPEN — rejected (422)
        resp = client.post(
            f"/groups/{gid}/status", json={"status": "ACTIVE"}, headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text
        assert "Cannot transition" in resp.json()["message"]

    def test_duplicate_code_409(self, admin_ctx):
        client, token = admin_ctx
        client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        resp = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 409, resp.text

    def test_level_program_mismatch_400(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post(
            "/groups",
            json={**GROUP_PAYLOAD, "level_id": "level-999"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text

    def test_capacity_invariant_422(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post(
            "/groups",
            json={**GROUP_PAYLOAD, "min_capacity": 30, "max_capacity": 5},
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_delete_planning_204(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        resp = client.delete(f"/groups/{gid}", headers=_auth(token))
        assert resp.status_code == 204, resp.text
        assert client.get(f"/groups/{gid}", headers=_auth(token)).status_code == 404

    def test_delete_non_planning_422(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        client.post(f"/groups/{gid}/status", json={"status": "OPEN"}, headers=_auth(token))
        resp = client.delete(f"/groups/{gid}", headers=_auth(token))
        assert resp.status_code == 422, resp.text

    def test_delete_referenced_409(self, admin_ctx, test_engine):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        with test_engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO lessons (id, group_id, tenant_id, "
                    "lesson_number, level_code, program_code, teacher_id, "
                    "teacher_name, status, version, created_at, "
                    "updated_at) "
                    "VALUES ('l1', :gid, :tenant, 1, '', '', '', '', "
                    "'SCHEDULED', 1, :now, :now)"
                ),
                {"gid": gid, "tenant": SCHOOL_A,
                 "now": datetime.now(timezone.utc)},
            )
        resp = client.delete(f"/groups/{gid}", headers=_auth(token))
        assert resp.status_code == 409, resp.text
        assert "referenced" in resp.json()["message"]

    def test_optimistic_concurrency_visible(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        client.put(f"/groups/{gid}", json={"name": "A"}, headers=_auth(token))
        client.put(f"/groups/{gid}", json={"name": "B"}, headers=_auth(token))
        body = client.get(f"/groups/{gid}", headers=_auth(token)).json()
        assert body["version"] == 3

    def test_full_lifecycle_flow(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        for target in ("OPEN", "ACTIVE", "PAUSED", "ACTIVE", "COMPLETED", "ARCHIVED"):
            resp = client.post(
                f"/groups/{gid}/status", json={"status": target}, headers=_auth(token),
            )
            assert resp.status_code == 200, f"{target}: {resp.text}"
            assert resp.json()["status"] == target
        # ARCHIVED is terminal — every further write rejected
        resp = client.post(
            f"/groups/{gid}/status", json={"status": "OPEN"}, headers=_auth(token),
        )
        assert resp.status_code == 422


class TestGroupsTenantIsolation:
    @pytest.fixture
    def two_tenants(self, client, test_engine):
        _seed_refs(test_engine, SCHOOL_A)
        _seed_refs(test_engine, SCHOOL_B)
        _provision_user(
            test_engine, "admin-a@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        _provision_user(
            test_engine, "admin-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_a = _switch(
            client, _login(client, "admin-a@example.com", "password1"), SCHOOL_A
        )
        token_b = _switch(
            client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B
        )
        return client, token_a, token_b

    def test_cross_tenant_get_403(self, two_tenants):
        client, token_a, token_b = two_tenants
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token_a)).json()["id"]
        resp = client.get(f"/groups/{gid}", headers=_auth(token_b))
        assert resp.status_code == 403, resp.text

    def test_cross_tenant_list_scoped(self, two_tenants):
        client, token_a, token_b = two_tenants
        payload_b = {**GROUP_PAYLOAD,
                     "subject_id": "subject-b", "program_id": "program-b",
                     "level_id": "level-b"}
        client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token_a))
        client.post(
            "/groups",
            json={**payload_b, "code": "G-B1"},
            headers=_auth(token_b),
        )
        assert [g["code"] for g in client.get("/groups", headers=_auth(token_a)).json()] == ["G-001"]
        assert [g["code"] for g in client.get("/groups", headers=_auth(token_b)).json()] == ["G-B1"]

    def test_cross_tenant_delete_403(self, two_tenants):
        client, token_a, token_b = two_tenants
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token_a)).json()["id"]
        resp = client.delete(f"/groups/{gid}", headers=_auth(token_b))
        assert resp.status_code == 403, resp.text

    def test_cross_tenant_same_code_allowed(self, two_tenants):
        client, token_a, token_b = two_tenants
        payload_b = {**GROUP_PAYLOAD,
                     "subject_id": "subject-b", "program_id": "program-b",
                     "level_id": "level-b"}
        assert client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token_a)).status_code == 201
        resp = client.post("/groups", json=payload_b, headers=_auth(token_b))
        assert resp.status_code == 201, resp.text


# ---------------------------------------------------------------------------
# ACT-29 (Enrollment V2) — GET /groups?subject_id=&program_id=&level_id=
#
# The enrolment desk asks for "the groups this enrollment could join", which is
# an equality on the three academic columns a group already carries (BCMP-003).
# No compatibility rule is invented: capacity, schedule and teacher are NOT
# part of the filter, and G-7 leaves live seat enforcement undecided. The
# filter is applied before the route paginates, which is the whole point — a
# narrowed page must be a page of matches rather than the matches that happen
# to land on the first unfiltered page.
# ---------------------------------------------------------------------------


def _seed_second_path(engine, tenant_id: str = SCHOOL_A) -> None:
    """A second, complete academic path inside ONE tenant, so "narrowed" can be
    told apart from "everything this tenant has"."""
    from app.models.curriculum import Curriculum
    from app.models.level import Level
    from app.models.program import Program
    from app.models.subject import Subject

    session = Session(engine)
    try:
        session.add_all(
            [
                Subject(id="subject-a2", school_id=tenant_id,
                        code="SUBA2", name="French"),
                Program(id="program-a2", school_id=tenant_id,
                        code="PA2", name="Prog Two"),
                Curriculum(id="curriculum-a2", school_id=tenant_id,
                           tenant_id=tenant_id, version=1,
                           program_id="program-a2",
                           code="CUR2", name="Second"),
                Level(id="level-a2", school_id=tenant_id,
                      curriculum_id="curriculum-a2",
                      code="LA2", name="Level Two"),
            ]
        )
        session.commit()
    finally:
        session.close()

SECOND_PATH_PAYLOAD = {
    **GROUP_PAYLOAD,
    "code": "G-A2",
    "name": "Beta",
    "subject_id": "subject-a2",
    "program_id": "program-a2",
    "level_id": "level-a2",
}


class TestGroupsAcademicPathFilter:
    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _seed_refs(test_engine)
        _seed_second_path(test_engine)
        _provision_user(
            test_engine, "filter-admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client,
            _login(client, "filter-admin@example.com", "password1"),
            SCHOOL_A,
        )
        client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        client.post("/groups", json=SECOND_PATH_PAYLOAD, headers=_auth(token))
        return client, token

    def _codes(self, client, token, **params) -> list[str]:
        resp = client.get("/groups", params=params, headers=_auth(token))
        assert resp.status_code == 200, resp.text
        return [g["code"] for g in resp.json()]

    def test_omitting_the_filters_is_the_list_that_shipped(self, admin_ctx):
        """Existing callers are unaffected: no filter means no narrowing."""
        client, token = admin_ctx
        assert self._codes(client, token) == ["G-001", "G-A2"]

    def test_one_criterion_narrows_on_that_column_alone(self, admin_ctx):
        client, token = admin_ctx
        assert self._codes(client, token, subject_id="subject-a") == ["G-001"]
        assert self._codes(client, token, program_id="program-a2") == ["G-A2"]
        assert self._codes(client, token, level_id="level-a") == ["G-001"]
    def test_the_three_columns_are_a_coherent_path_not_a_free_mix(
        self, admin_ctx,
    ):
        """ADR-030 §4 invariant 3 — level↔program consistency is enforced at
        creation (through the curriculum), so no group exists that keeps a
        program and moves to another program's level: the filter never has to
        arbitrate an incoherent row. The subject IS independent of the pair,
        and naming it is what separates two otherwise identical paths."""
        client, token = admin_ctx
        mixed = client.post(
            "/groups",
            json={**GROUP_PAYLOAD, "code": "G-MIX", "name": "Mixed",
                  "level_id": "level-a2"},
            headers=_auth(token),
        )
        assert mixed.status_code == 400, mixed.text
        aside = client.post(
            "/groups",
            json={**GROUP_PAYLOAD, "code": "G-SUB2", "name": "Aside",
                  "subject_id": "subject-a2"},
            headers=_auth(token),
        )
        assert aside.status_code == 201, aside.text
        # The same program and level, two subjects — both are compatible until
        # the subject is named, and nothing is defaulted on the caller's behalf.
        assert self._codes(
            client, token, program_id="program-a", level_id="level-a",
        ) == ["G-001", "G-SUB2"]
        assert self._codes(
            client, token,
            subject_id="subject-a", program_id="program-a", level_id="level-a",
        ) == ["G-001"]

    def test_no_academic_criterion_reads_capacity_status_or_a_teacher(
        self, admin_ctx,
    ):
        """G-7 / T-2 — "compatible" means the academic path matches and nothing
        more. A full group in PLANNING with no teacher still matches, because
        seats, status and staffing are not part of this question."""
        client, token = admin_ctx
        full = client.post(
            "/groups",
            json={**GROUP_PAYLOAD, "code": "G-FULL", "name": "Full",
                  "min_capacity": 1, "max_capacity": 1},
            headers=_auth(token),
        )
        assert full.status_code == 201, full.text
        assert full.json()["status"] == "PLANNING"
        assert "G-FULL" in self._codes(client, token, subject_id="subject-a")
    def test_the_filter_runs_before_the_page_so_a_late_match_is_found(
        self, admin_ctx,
    ):
        """The defect this closes: the desk used to read one unfiltered page and
        filter in the browser, so a compatible group past row 20 was invisible.
        Nineteen more groups on the first path push the single second-path group
        off the default page — the list is ordered by name, so the filler sorts
        ahead of it — and the narrowed read still returns it."""
        client, token = admin_ctx
        for n in range(19):
            resp = client.post(
                "/groups",
                json={**GROUP_PAYLOAD, "code": f"G-1{n:02d}",
                      "name": f"Alpha {n:02d}"},
                headers=_auth(token),
            )
            assert resp.status_code == 201, resp.text
        unfiltered_page = self._codes(client, token)
        assert len(unfiltered_page) == 20
        assert "G-A2" not in unfiltered_page
        assert self._codes(client, token, subject_id="subject-a2") == ["G-A2"]

    def test_it_cannot_see_another_tenants_group(self, client, test_engine):
        """TI-1 — the filter narrows a tenant-scoped read. Naming another
        tenant's subject returns nothing, never that tenant's row."""
        _seed_refs(test_engine, SCHOOL_A)
        _seed_refs(test_engine, SCHOOL_B)
        for email, tenant in (
            ("filter-a@example.com", SCHOOL_A), ("filter-b@example.com", SCHOOL_B),
        ):
            _provision_user(
                test_engine, email, "password1",
                tenant_id=tenant, permission_codes=ADMIN_CODES,
            )
        token_a = _switch(
            client, _login(client, "filter-a@example.com", "password1"), SCHOOL_A,
        )
        token_b = _switch(
            client, _login(client, "filter-b@example.com", "password1"), SCHOOL_B,
        )
        client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token_a))
        client.post(
            "/groups",
            json={**GROUP_PAYLOAD, "code": "G-B1", "subject_id": "subject-b",
                  "program_id": "program-b", "level_id": "level-b"},
            headers=_auth(token_b),
        )
        assert self._codes(client, token_a, subject_id="subject-b") == []
        assert self._codes(client, token_b, subject_id="subject-b") == ["G-B1"]


# ---------------------------------------------------------------------------
# CAP-04 (OD-G7) — GET /groups/{group_id}/occupancy
#
# The owner decision recorded in Product Truth row G-7: a seat is occupied when
# the enrollment is ACTIVE **and** its current group is this group. PAUSED,
# PENDING, WAITING_PLACEMENT, WAITING_PAYMENT and every terminal status do not
# occupy one.
#
# Occupancy is a bounded sub-resource, NOT a field of GroupResponse: the group
# reads keep exactly the payload they ship today. Capacity stays declarative —
# the response never compares the count to max_capacity, so there is no
# available-seats, no full/available state and no threshold here, and nothing
# blocks an enrollment.
#
# Every status below is reached through the real enrollment routes, so what is
# proved is the deployed behaviour of the two APIs together rather than rows
# written behind them.
# ---------------------------------------------------------------------------

OCCUPANCY_CODES = (
    "groups.view", "groups.create",
    "enrollments.create", "enrollments.update",
)


def _seed_school_and_students(engine, tenant_id: str, count: int) -> list[str]:
    """A school row plus ``count`` students in it, so an enrollment can exist.

    One student per enrollment: the open-enrollment invariant (ADR-029 §6.5)
    allows a single open enrollment per student/subject, and each seat needs its
    own occupant. Nothing else about them is meaningful here.
    """
    from datetime import date

    from app.domains.student.entities.student import Gender
    from app.models.school import School
    from app.models.student import Student

    suffix = "a" if tenant_id == SCHOOL_A else "b"
    ids = [f"student-{suffix}{i:02d}" for i in range(count)]
    session = Session(engine)
    try:
        session.merge(School(id=tenant_id, name=f"School {tenant_id}", code=tenant_id))
        session.add_all([
            Student(
                id=student_id, school_id=tenant_id,
                student_code=f"S-{suffix.upper()}{i:02d}", first_name="Seat",
                last_name=f"Holder {i:02d}", gender=Gender.MALE,
                enrollment_date=date(2026, 1, 1),
            )
            for i, student_id in enumerate(ids)
        ])
        session.commit()
    finally:
        session.close()
    return ids


class TestGroupOccupancy:
    """CAP-04 — the occupied-seat fact, end to end."""

    SEATS = 3

    @pytest.fixture
    def ctx(self, client, test_engine):
        _seed_refs(test_engine)
        students = _seed_school_and_students(test_engine, SCHOOL_A, self.SEATS)
        _provision_user(
            test_engine, "seats-a@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=OCCUPANCY_CODES,
        )
        token = _switch(
            client, _login(client, "seats-a@example.com", "password1"), SCHOOL_A,
        )
        created = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        assert created.status_code == 201, created.text
        return client, token, created.json()["id"], students

    @staticmethod
    def _occupancy(client, token, group_id) -> dict:
        resp = client.get(
            f"/groups/{group_id}/occupancy", headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        return resp.json()

    @classmethod
    def _count(cls, client, token, group_id) -> int:
        return cls._occupancy(client, token, group_id)["occupied_count"]

    @staticmethod
    def _enroll(client, token, group_id, student_id) -> str:
        """One enrollment placed in ``group_id``, left in its initial status."""
        resp = client.post(
            "/enrollments",
            json={
                "student_id": student_id,
                "subject_id": "subject-a",
                "program_id": "program-a",
                "level_id": "level-a",
                "level_code": "LA",
                "level_name": "Level One",
                "group_id": group_id,
            },
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        return resp.json()["id"]

    @staticmethod
    def _transition(client, token, enrollment_id, action, **body) -> None:
        resp = client.post(
            f"/enrollments/{enrollment_id}/{action}",
            json=body or None,
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text

    def test_a_group_with_no_enrollments_reports_zero(self, ctx):
        client, token, gid, _ = ctx
        assert self._occupancy(client, token, gid) == {
            "group_id": gid, "occupied_count": 0,
        }

    def test_the_contract_is_the_group_and_the_count_only(self, ctx):
        """No available seats, no capacity, no full/available state, no
        percentage: OD-G7 authorized the fact and nothing derived from it."""
        client, token, gid, students = ctx
        self._transition(
            client, token, self._enroll(client, token, gid, students[0]),
            "activate",
        )
        body = self._occupancy(client, token, gid)
        assert sorted(body) == ["group_id", "occupied_count"]
        assert body == {"group_id": gid, "occupied_count": 1}

    def test_group_reads_are_unchanged_by_this_capability(self, ctx):
        """GroupResponse is untouched: no group read gained a count, and the
        declared capacities are still just declarations."""
        client, token, gid, students = ctx
        self._transition(
            client, token, self._enroll(client, token, gid, students[0]),
            "activate",
        )
        one = client.get(f"/groups/{gid}", headers=_auth(token))
        assert one.status_code == 200, one.text
        listed = client.get("/groups", headers=_auth(token))
        assert listed.status_code == 200, listed.text
        for body in (one.json(), listed.json()[0]):
            assert not [
                key for key in body
                if "occupanc" in key or "occupied" in key or "count" in key
                or "seat" in key or "available" in key
            ], sorted(body)
            assert body["min_capacity"] == GROUP_PAYLOAD["min_capacity"]
            assert body["max_capacity"] == GROUP_PAYLOAD["max_capacity"]

    def test_only_active_enrollments_occupy_a_seat(self, ctx):
        """The predicate, walked through the lifecycle: a placed-but-pending
        enrollment holds nothing, activating it takes a seat, pausing releases
        it, resuming takes it back, and withdrawing releases it for good."""
        client, token, gid, students = ctx
        enrollment_id = self._enroll(client, token, gid, students[0])
        # PENDING — placed in the group, not ACTIVE.
        assert self._count(client, token, gid) == 0

        self._transition(client, token, enrollment_id, "activate")
        assert self._count(client, token, gid) == 1

        self._transition(client, token, enrollment_id, "pause")
        assert self._count(client, token, gid) == 0

        self._transition(client, token, enrollment_id, "resume")
        assert self._count(client, token, gid) == 1

        self._transition(client, token, enrollment_id, "withdraw", reason="left")
        assert self._count(client, token, gid) == 0

    def test_the_count_is_the_number_of_active_occupants(self, ctx):
        client, token, gid, students = ctx
        for index, student_id in enumerate(students, start=1):
            self._transition(
                client, token, self._enroll(client, token, gid, student_id),
                "activate",
            )
            assert self._count(client, token, gid) == index

    def test_a_full_group_is_reported_not_enforced(self, ctx):
        """max_capacity is a declaration: the count may reach it and the API
        neither blocks the enrollment nor says anything about fullness."""
        client, token, gid, students = ctx
        small = client.post(
            "/groups",
            json={**GROUP_PAYLOAD, "code": "G-ONE", "name": "One Seat",
                  "min_capacity": 1, "max_capacity": 1},
            headers=_auth(token),
        )
        assert small.status_code == 201, small.text
        small_id = small.json()["id"]
        for student_id in students[:2]:
            self._transition(
                client, token, self._enroll(client, token, small_id, student_id),
                "activate",
            )
        # Two occupants in a one-seat group: nothing refused it, and the answer
        # is still just the number.
        assert self._occupancy(client, token, small_id) == {
            "group_id": small_id, "occupied_count": 2,
        }

    def test_each_group_is_counted_on_its_own(self, ctx):
        client, token, gid, students = ctx
        second = client.post(
            "/groups",
            json={**GROUP_PAYLOAD, "code": "G-002", "name": "Beta"},
            headers=_auth(token),
        )
        assert second.status_code == 201, second.text
        second_id = second.json()["id"]
        self._transition(
            client, token, self._enroll(client, token, gid, students[0]),
            "activate",
        )
        self._transition(
            client, token, self._enroll(client, token, second_id, students[1]),
            "activate",
        )
        self._transition(
            client, token, self._enroll(client, token, second_id, students[2]),
            "activate",
        )
        assert self._count(client, token, gid) == 1
        assert self._count(client, token, second_id) == 2


class TestGroupOccupancyAuthorization:
    """The existing groups RBAC gate and the existing ownership probe — CAP-04
    introduced no permission of its own and no role name."""

    def test_requires_authentication(self, client, test_engine):
        _seed_refs(test_engine)
        assert client.get("/groups/any-group/occupancy").status_code == 401

    def test_requires_the_existing_view_permission(self, client, test_engine):
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "seats-none@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "seats-none@example.com", "password1"), SCHOOL_A,
        )
        resp = client.get("/groups/any-group/occupancy", headers=_auth(token))
        assert resp.status_code == 403, resp.text

    def test_groups_view_alone_is_enough(self, client, test_engine):
        """A read gated on the read permission: the same ``groups.view`` that
        already authorizes ``GET /groups/{id}``, with nothing added."""
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "seats-admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        admin = _switch(
            client, _login(client, "seats-admin@example.com", "password1"),
            SCHOOL_A,
        )
        gid = client.post(
            "/groups", json=GROUP_PAYLOAD, headers=_auth(admin),
        ).json()["id"]
        _provision_user(
            test_engine, "seats-view@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("groups.view",),
        )
        viewer = _switch(
            client, _login(client, "seats-view@example.com", "password1"), SCHOOL_A,
        )
        resp = client.get(f"/groups/{gid}/occupancy", headers=_auth(viewer))
        assert resp.status_code == 200, resp.text
        assert resp.json() == {"group_id": gid, "occupied_count": 0}

    def test_unknown_group_is_404(self, client, test_engine):
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "seats-404@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "seats-404@example.com", "password1"), SCHOOL_A,
        )
        resp = client.get("/groups/no-such-group/occupancy", headers=_auth(token))
        assert resp.status_code == 404, resp.text

    def test_another_tenants_group_is_403_not_a_count(self, client, test_engine):
        """TI-1 / ID-008A F4 — the ownership probe answers first, so tenant B
        learns nothing about tenant A's group, not even that it is empty."""
        _seed_refs(test_engine, SCHOOL_A)
        _seed_refs(test_engine, SCHOOL_B)
        for email, tenant in (
            ("seats-ta@example.com", SCHOOL_A), ("seats-tb@example.com", SCHOOL_B),
        ):
            _provision_user(
                test_engine, email, "password1",
                tenant_id=tenant, permission_codes=ADMIN_CODES,
            )
        token_a = _switch(
            client, _login(client, "seats-ta@example.com", "password1"), SCHOOL_A,
        )
        token_b = _switch(
            client, _login(client, "seats-tb@example.com", "password1"), SCHOOL_B,
        )
        gid = client.post(
            "/groups", json=GROUP_PAYLOAD, headers=_auth(token_a),
        ).json()["id"]
        resp = client.get(f"/groups/{gid}/occupancy", headers=_auth(token_b))
        assert resp.status_code == 403, resp.text
        # A refused read carries no count, only the error detail.
        assert "occupied_count" not in resp.json()







