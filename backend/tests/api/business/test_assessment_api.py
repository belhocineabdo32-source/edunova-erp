"""BCMP-007 (Assessment BC) — assessment API end-to-end tests (ADR-034 §5/§6/§7).

Covers: authorization gates (assessment.view/create/update/grade/result —
NO assessment.delete), the 10-endpoint CRUD surface (create/list/get/
start/complete/publish/reschedule/reopen/results/notes), the ratified
lifecycle (SCHEDULED -> IN_PROGRESS -> COMPLETED -> PUBLISHED terminal;
reschedule IN_PROGRESS->SCHEDULED; reopen COMPLETED->IN_PROGRESS), the
reference parity (missing program/level/group/student 404 — cross-BC
frozen readers; level<->program mismatch 422), the roster invariant
(>= 1 student; unknown student on RecordResult 400), error mapping
(400/404/409/422 — lifecycle violations 409 per ADR-034 §5.5;
BCMP-007A F-1), tenant isolation (ownership probe -> 403, tenant-
scoped lists), and the schema boundary (school_id mirror of tenant_id;
no version exposed; status as uppercase token; no assessment_type).
"""

from __future__ import annotations

from datetime import date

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
    "assessment.view", "assessment.create", "assessment.update",
    "assessment.grade", "assessment.result",
)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_assessment_api.db"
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
    # legacy ORM model for Assessment — ADR-034 §11) — create them
    # explicitly, mirroring the migration DDL.
    from app.infrastructure.persistence.assessment.assessment_tables import (
        assessment_notes_table,
        assessment_results_table,
        assessments_table,
    )

    assessments_table.create(engine)
    assessment_results_table.create(engine)
    assessment_notes_table.create(engine)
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
        for table in ("assessment_notes", "assessment_results", "assessments"):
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
    from app.models.group import Group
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
                Group(
                    id=f"grp-{suffix}", school_id=tenant_id,
                    tenant_id=tenant_id, version=1,
                    subject_id=f"subj-{suffix}",
                    program_id=f"prog-{suffix}",
                    level_id=f"lvl-{suffix}",
                    code=f"G{suffix.upper()}", name="Group One",
                    status="ACTIVE",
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
                id=student_id, school_id=tenant_id, student_code=f"S-{student_id}",
                first_name="Ada", last_name="Lovelace",
                gender="female", enrollment_date=date(2026, 1, 1),
                status=StudentStatus.ACTIVE,
            )
        )
        session.commit()
    finally:
        session.close()


def _create_payload(**overrides) -> dict:
    payload = {
        "program_id": "prog-a",
        "level_id": "lvl-a",
        "student_ids": ["stu-1", "stu-2"],
        "group_id": "grp-a",
        "scheduled_date": "2026-05-01",
    }
    payload.update(overrides)
    return payload


def _create_assessment_api(client, token, **overrides) -> dict:
    resp = client.post(
        "/assessments",
        json=_create_payload(**overrides),
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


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


class TestAssessmentAuthorization:
    def test_endpoints_require_authentication(self, client):
        assert client.get("/assessments").status_code == 401
        assert (
            client.post("/assessments", json=_create_payload()).status_code == 401
        )
        for action in ("start", "complete", "publish", "reschedule",
                       "reopen", "results", "notes"):
            url = f"/assessments/x/{action}"
            body = (
                {"content": "n"} if action == "notes"
                else {"student_id": "s"} if action == "results"
                else {} if action == "reschedule"
                else None
            )
            assert (
                client.post(url, json=body).status_code == 401
            ), action

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        assert (
            client.get("/assessments", headers=_auth(token)).status_code == 403
        )
        assert (
            client.get("/assessments/x", headers=_auth(token)).status_code == 403
        )

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "creator@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("assessment.view",),
        )
        token = _switch(
            client, _login(client, "creator@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/assessments", json=_create_payload(), headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_requires_update_permission(self, client, test_engine):
        _provision_user(
            test_engine, "updater@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("assessment.view", "assessment.create"),
        )
        token = _switch(
            client, _login(client, "updater@example.com", "password1"), SCHOOL_A,
        )
        for action in ("start", "complete", "reschedule", "reopen", "notes"):
            url = f"/assessments/x/{action}"
            body = {"content": "n"} if action == "notes" else None
            assert (
                client.post(url, json=body, headers=_auth(token)).status_code
                == 403
            ), action

    def test_requires_grade_permission(self, client, test_engine):
        _provision_user(
            test_engine, "grader@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=(
                "assessment.view", "assessment.create", "assessment.update",
            ),
        )
        token = _switch(
            client, _login(client, "grader@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/assessments/x/results",
            json={"student_id": "s", "pass_fail": "PASS"},
            headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_requires_result_permission(self, client, test_engine):
        _provision_user(
            test_engine, "publisher@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=(
                "assessment.view", "assessment.create", "assessment.update",
                "assessment.grade",
            ),
        )
        token = _switch(
            client, _login(client, "publisher@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/assessments/x/publish", headers=_auth(token),
        )
        assert resp.status_code == 403


class TestAssessmentCrud:
    def test_create_and_get_roundtrip(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine, "stu-1")
        _seed_student(test_engine, "stu-2")
        client, token, _ = admin_ctx
        created = _create_assessment_api(client, token)
        assert created["status"] == "SCHEDULED"
        assert created["school_id"] == SCHOOL_A
        assert created["program_id"] == "prog-a"
        assert created["level_id"] == "lvl-a"
        assert len(created["results"]) == 2
        assert created["scheduled_date"] == "2026-05-01"
        assert "version" not in created
        assert "assessment_type" not in created

        fetched = client.get(
            f"/assessments/{created['id']}", headers=_auth(token),
        )
        assert fetched.status_code == 200
        assert fetched.json()["id"] == created["id"]
        assert len(fetched.json()["results"]) == 2

    def test_list_returns_created_assessments(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine, "stu-1")
        _seed_student(test_engine, "stu-2")
        client, token, _ = admin_ctx
        _create_assessment_api(client, token)
        resp = client.get("/assessments", headers=_auth(token))
        assert resp.status_code == 200
        assert len(resp.json()) == 1

    def test_list_status_filter(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine, "stu-1")
        _seed_student(test_engine, "stu-2")
        client, token, _ = admin_ctx
        _create_assessment_api(client, token)
        resp = client.get(
            "/assessments?status=SCHEDULED", headers=_auth(token),
        )
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        resp = client.get(
            "/assessments?status=PUBLISHED", headers=_auth(token),
        )
        assert resp.json() == []

    def test_list_filters_mutually_exclusive(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        resp = client.get(
            "/assessments?status=SCHEDULED&group_id=grp-a",
            headers=_auth(token),
        )
        assert resp.status_code == 422

    def test_missing_program_404(self, client, test_engine, admin_ctx):
        _seed_student(test_engine, "stu-1")
        client, token, _ = admin_ctx
        resp = client.post(
            "/assessments",
            json=_create_payload(program_id="ghost"),
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_missing_level_404(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine, "stu-1")
        client, token, _ = admin_ctx
        resp = client.post(
            "/assessments",
            json=_create_payload(level_id="ghost"),
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_missing_group_404(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine, "stu-1")
        client, token, _ = admin_ctx
        resp = client.post(
            "/assessments",
            json=_create_payload(group_id="ghost"),
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_missing_student_404(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine, "stu-1")
        client, token, _ = admin_ctx
        resp = client.post(
            "/assessments",
            json=_create_payload(student_ids=["ghost"]),
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_empty_roster_422(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine, "stu-1")
        client, token, _ = admin_ctx
        resp = client.post(
            "/assessments",
            json=_create_payload(student_ids=[]),
            headers=_auth(token),
        )
        assert resp.status_code == 422  # schema: min_length=1

    def test_level_not_in_program_422(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_refs(test_engine, SCHOOL_B)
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
                    id="cur-other", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, program_id="prog-other",
                    code="CUR", name="Default",
                ),
            ])
            session.add(
                Level(
                    id="lvl-other", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, curriculum_id="cur-other",
                    code="LO", name="Other Level",
                )
            )
            session.commit()
        finally:
            session.close()
        _seed_student(test_engine, "stu-1")
        client, token, _ = admin_ctx
        resp = client.post(
            "/assessments",
            json=_create_payload(level_id="lvl-other"),
            headers=_auth(token),
        )
        assert resp.status_code == 422

    def test_foreign_tenant_student_404(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine, "stu-1", SCHOOL_B)  # student of tenant-b
        client, token, _ = admin_ctx
        resp = client.post(
            "/assessments",
            json=_create_payload(student_ids=["stu-1"]),
            headers=_auth(token),
        )
        assert resp.status_code == 404


class TestAssessmentLifecycle:
    @pytest.fixture
    def seeded(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine, "stu-1")
        _seed_student(test_engine, "stu-2")
        return admin_ctx

    def _create(self, client, token) -> str:
        return _create_assessment_api(client, token)["id"]

    def test_full_lifecycle_to_published(self, client, test_engine, seeded):
        client, token, _ = seeded
        aid = self._create(client, token)
        assert client.post(
            f"/assessments/{aid}/start", headers=_auth(token),
        ).json()["status"] == "IN_PROGRESS"
        assert client.post(
            f"/assessments/{aid}/complete", headers=_auth(token),
        ).json()["status"] == "COMPLETED"
        published = client.post(
            f"/assessments/{aid}/publish", headers=_auth(token),
        )
        assert published.status_code == 200
        assert published.json()["status"] == "PUBLISHED"

    def test_published_is_terminal_409(self, client, test_engine, seeded):
        """Lifecycle: reopen from PUBLISHED is a state conflict -> 409
        (ADR-034 §5.5 item 5; BCMP-007A F-1 — was 400)."""
        client, token, _ = seeded
        aid = self._create(client, token)
        client.post(f"/assessments/{aid}/start", headers=_auth(token))
        client.post(f"/assessments/{aid}/complete", headers=_auth(token))
        client.post(f"/assessments/{aid}/publish", headers=_auth(token))
        resp = client.post(
            f"/assessments/{aid}/reopen", headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_reschedule_back_to_scheduled(self, client, test_engine, seeded):
        client, token, _ = seeded
        aid = self._create(client, token)
        client.post(f"/assessments/{aid}/start", headers=_auth(token))
        resp = client.post(
            f"/assessments/{aid}/reschedule",
            json={"scheduled_date": "2026-06-01"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "SCHEDULED"
        assert body["scheduled_date"] == "2026-06-01"

    def test_reopen_completed_to_in_progress(self, client, test_engine, seeded):
        client, token, _ = seeded
        aid = self._create(client, token)
        client.post(f"/assessments/{aid}/start", headers=_auth(token))
        client.post(f"/assessments/{aid}/complete", headers=_auth(token))
        resp = client.post(
            f"/assessments/{aid}/reopen", headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "IN_PROGRESS"

    def test_complete_from_scheduled_409(self, client, test_engine, seeded):
        """Lifecycle: complete from SCHEDULED is a state conflict -> 409
        (ADR-034 §5.5 item 5; BCMP-007A F-1 — was 400)."""
        client, token, _ = seeded
        aid = self._create(client, token)
        resp = client.post(
            f"/assessments/{aid}/complete", headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_missing_assessment_404(self, client, test_engine, seeded):
        client, token, _ = seeded
        resp = client.post(
            "/assessments/ghost/start", headers=_auth(token),
        )
        assert resp.status_code == 404


class TestResultsAndNotes:
    @pytest.fixture
    def in_progress(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine, "stu-1")
        _seed_student(test_engine, "stu-2")
        client, token, _ = admin_ctx
        aid = _create_assessment_api(client, token)["id"]
        client.post(f"/assessments/{aid}/start", headers=_auth(token))
        return client, token, aid

    def test_record_pass_and_fail_results(self, client, test_engine, in_progress):
        client, token, aid = in_progress
        passed = client.post(
            f"/assessments/{aid}/results",
            json={
                "student_id": "stu-1", "overall_score": "85.00",
                "overall_grade": "A", "pass_fail": "PASS",
            },
            headers=_auth(token),
        )
        assert passed.status_code == 201
        assert passed.json()["pass_fail"] == "PASS"
        failed = client.post(
            f"/assessments/{aid}/results",
            json={
                "student_id": "stu-2", "overall_score": "40.00",
                "pass_fail": "FAIL",
            },
            headers=_auth(token),
        )
        assert failed.status_code == 201
        assert failed.json()["pass_fail"] == "FAIL"

    def test_unknown_student_result_400(self, client, test_engine, in_progress):
        client, token, aid = in_progress
        resp = client.post(
            f"/assessments/{aid}/results",
            json={"student_id": "ghost", "pass_fail": "PASS"},
            headers=_auth(token),
        )
        assert resp.status_code == 400

    def test_invalid_pass_fail_token_422(self, client, test_engine, in_progress):
        client, token, aid = in_progress
        resp = client.post(
            f"/assessments/{aid}/results",
            json={"student_id": "stu-1", "pass_fail": "MAYBE"},
            headers=_auth(token),
        )
        assert resp.status_code == 422  # schema pattern

    def test_add_note(self, client, test_engine, in_progress):
        client, token, aid = in_progress
        resp = client.post(
            f"/assessments/{aid}/notes",
            json={"content": "a note"},
            headers=_auth(token),
        )
        assert resp.status_code == 201
        assert resp.json()["content"] == "a note"
        assert resp.json()["assessment_id"] == aid
        fetched = client.get(f"/assessments/{aid}", headers=_auth(token))
        assert len(fetched.json()["notes"]) == 1

    def test_note_content_too_long_422(self, client, test_engine, in_progress):
        client, token, aid = in_progress
        resp = client.post(
            f"/assessments/{aid}/notes",
            json={"content": "x" * 2001},
            headers=_auth(token),
        )
        assert resp.status_code == 422  # schema max_length=2000

    def test_result_blocked_after_publish_409(self, client, test_engine, in_progress):
        """Lifecycle guard: record_result on PUBLISHED is a state conflict
        -> 409 (ADR-034 §5.5; BCMP-007A F-1 — was 400)."""
        client, token, aid = in_progress
        client.post(f"/assessments/{aid}/complete", headers=_auth(token))
        client.post(f"/assessments/{aid}/publish", headers=_auth(token))
        resp = client.post(
            f"/assessments/{aid}/results",
            json={"student_id": "stu-1", "pass_fail": "PASS"},
            headers=_auth(token),
        )
        assert resp.status_code == 409


class TestTenantIsolation:
    @pytest.fixture
    def tenant_a_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin-a@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin-a@example.com", "password1"), SCHOOL_A,
        )
        return client, token, test_engine

    def _provision_b(self, client, test_engine):
        _provision_user(
            test_engine, "admin-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        return _switch(
            client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B,
        )

    def test_foreign_tenant_get_is_403(self, client, test_engine, tenant_a_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine, "stu-1")
        _seed_student(test_engine, "stu-2")
        client, token_a, _ = tenant_a_ctx
        aid = _create_assessment_api(client, token_a)["id"]
        token_b = self._provision_b(client, test_engine)
        resp = client.get(f"/assessments/{aid}", headers=_auth(token_b))
        assert resp.status_code == 403

    def test_foreign_tenant_mutation_is_404(self, client, test_engine, tenant_a_ctx):
        """Mutation parity (BCMP-006 precedent): cross-tenant mutations
        return 404 — the handler's tenant check is tenant-neutral (no data
        leak, no cross-tenant visibility); only the GET {id} ownership
        probe returns 403 (ID-008A)."""
        _seed_refs(test_engine)
        _seed_student(test_engine, "stu-1")
        _seed_student(test_engine, "stu-2")
        client, token_a, _ = tenant_a_ctx
        aid = _create_assessment_api(client, token_a)["id"]
        token_b = self._provision_b(client, test_engine)
        resp = client.post(
            f"/assessments/{aid}/start", headers=_auth(token_b),
        )
        assert resp.status_code == 404

    def test_tenant_scoped_lists(self, client, test_engine, tenant_a_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine, "stu-1")
        _seed_student(test_engine, "stu-2")
        client, token_a, _ = tenant_a_ctx
        _create_assessment_api(client, token_a)
        token_b = self._provision_b(client, test_engine)
        resp = client.get("/assessments", headers=_auth(token_b))
        assert resp.status_code == 200
        assert resp.json() == []