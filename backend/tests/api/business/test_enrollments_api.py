"""BCMP-002 (Enrollment BC) — enrollments API end-to-end tests.

Covers the ADR-028 §14 exit criteria exercised via HTTP: authorization
gates (enrollments.view/create/update), tenant isolation (403 cross-tenant,
scoped lists), ADR-029 §7.4 cancel-on-ACTIVE equivalence, the ratified
command surface (assign-group/pause/resume/promote/withdraw/fail), the
open-enrollment invariant (409), legacy parity (activate-without-group 422),
and optimistic concurrency (version in responses).
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import date, datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.domains.student.entities.student import Gender
from app.main import app
from app.models.curriculum import Curriculum
from app.models.group import Group
from app.models.level import Level
from app.models.program import Program
from app.models.school import School
from app.models.scope import Scope
from app.models.student import Student
from app.models.subject import Subject

SCHOOL_A = "tenant-a"
SCHOOL_B = "tenant-b"

ENROLLMENT_PAYLOAD = {
    "student_id": "student-1",
    "subject_id": "subject-1",
    "program_id": "program-1",
    "level_id": "level-1",
    "level_code": "L1",
    "level_name": "Level 1",
    "group_id": "group-1",
}


def _tenant_payload(suffix: str) -> dict:
    """ACADEMIC-01 — a self-consistent payload for the ``{suffix}`` academic
    chain (student/subject/program/level/group all owned by that tenant)."""
    return {
        "student_id": f"student-{suffix}",
        "subject_id": f"subject-{suffix}",
        "program_id": f"program-{suffix}",
        "level_id": f"level-{suffix}",
        "level_code": f"L{suffix}",
        "level_name": f"Level {suffix}",
        "group_id": f"group-{suffix}",
    }


def _provision_academic_chain(engine, tenant_id: str, suffix: str) -> None:
    """ACADEMIC-01 — production-shaped academic reference rows so the
    enrollment academic-context validator has a real chain to resolve,
    mirroring ``test_group_application.seeded``."""
    session = Session(engine)
    try:
        school = School(id=tenant_id, name=f"School {tenant_id}", code=tenant_id)
        student = Student(
            id=f"student-{suffix}", school_id=tenant_id,
            student_code=f"S-{suffix}", first_name="Test",
            last_name=f"Student {suffix}", gender=Gender.MALE,
            enrollment_date=date(2026, 1, 1),
        )
        subject = Subject(
            id=f"subject-{suffix}", school_id=tenant_id,
            code=f"SUB-{suffix}", name=f"Subject {suffix}",
        )
        program = Program(
            id=f"program-{suffix}", school_id=tenant_id,
            code=f"PRG-{suffix}", name=f"Program {suffix}",
        )
        curriculum = Curriculum(
            id=f"curriculum-{suffix}", school_id=tenant_id,
            tenant_id=tenant_id, version=1, program_id=f"program-{suffix}",
            code=f"CUR-{suffix}", name=f"Curriculum {suffix}",
        )
        level = Level(
            id=f"level-{suffix}", school_id=tenant_id,
            curriculum_id=f"curriculum-{suffix}",
            code=f"L{suffix}", name=f"Level {suffix}",
        )
        scope = Scope(
            id=f"scope-{suffix}", school_id=tenant_id,
            level_id=f"level-{suffix}", code=f"SCP-{suffix}",
            name=f"Scope {suffix}",
        )
        group = Group(
            id=f"group-{suffix}", school_id=tenant_id,
            subject_id=f"subject-{suffix}", program_id=f"program-{suffix}",
            level_id=f"level-{suffix}", code=f"G-{suffix}",
            name=f"Group {suffix}",
        )
        session.add_all([school, student, subject, program, curriculum, level, scope, group])
        session.commit()
    finally:
        session.close()


def _provision_alternate_chain(engine, tenant_id: str) -> None:
    """ACADEMIC-01 — a same-tenant *unrelated* academic path used by the
    negative integrity tests: a foreign subject, a foreign program with its
    own curriculum/level, and a sibling level of program-1's curriculum."""
    session = Session(engine)
    try:
        subject_alt = Subject(
            id="subject-alt", school_id=tenant_id,
            code="SUB-ALT", name="Subject Alt",
        )
        program_alt = Program(
            id="program-alt", school_id=tenant_id,
            code="PRG-ALT", name="Program Alt",
        )
        curriculum_alt = Curriculum(
            id="curriculum-alt", school_id=tenant_id,
            tenant_id=tenant_id, version=1, program_id="program-alt",
            code="CUR-ALT", name="Curriculum Alt",
        )
        level_alt = Level(
            id="level-alt", school_id=tenant_id,
            curriculum_id="curriculum-alt", code="L-ALT", name="Level Alt",
        )
        sibling_level = Level(
            id="level-1b", school_id=tenant_id,
            curriculum_id="curriculum-1", code="L1B", name="Level 1B",
        )
        session.add_all([subject_alt, program_alt, curriculum_alt, level_alt, sibling_level])
        session.commit()
    finally:
        session.close()


def _provision_group(
    engine, tenant_id: str, group_id: str,
    subject_id: str, program_id: str, level_id: str,
) -> None:
    """A single group row on an explicit academic chain."""
    session = Session(engine)
    try:
        session.add(
            Group(
                id=group_id, school_id=tenant_id,
                subject_id=subject_id, program_id=program_id,
                level_id=level_id, code=f"G-{group_id}",
                name=f"Group {group_id}",
            )
        )
        session.commit()
    finally:
        session.close()


def _provision_sibling_group(engine, tenant_id: str, group_id: str) -> None:
    """ACADEMIC-01 — a *second* group on the same academic chain as
    ``group-1`` (subject-1 / program-1 / level-1), so assignment and transfer
    tests move an enrollment onto a real, compatible destination instead of a
    fabricated identifier."""
    _provision_group(
        engine, tenant_id, group_id, "subject-1", "program-1", "level-1",
    )


def _provision_roster_fixtures(engine, tenant_id: str) -> None:
    """ACT-10 - a second populated group, an empty group and two extra
    students, all inside ``tenant_id`` and on the SAME academic chain as
    ``group-1`` (subject-1 / program-1 / level-1) so the academic-context
    validator accepts every roster enrollment."""
    session = Session(engine)
    try:
        session.add_all([
            Student(
                id="student-1b", school_id=tenant_id,
                student_code="S-1B", first_name="Test",
                last_name="Student 1B", gender=Gender.FEMALE,
                enrollment_date=date(2026, 1, 1),
            ),
            Student(
                id="student-1c", school_id=tenant_id,
                student_code="S-1C", first_name="Test",
                last_name="Student 1C", gender=Gender.MALE,
                enrollment_date=date(2026, 1, 1),
            ),
            Group(
                id="group-1b", school_id=tenant_id,
                subject_id="subject-1", program_id="program-1",
                level_id="level-1", code="G-1B", name="Group 1B",
            ),
            Group(
                id="group-1e", school_id=tenant_id,
                subject_id="subject-1", program_id="program-1",
                level_id="level-1", code="G-1E", name="Group 1E",
            ),
        ])
        session.commit()
    finally:
        session.close()


def _provision_paging_students(engine, tenant_id: str, count: int) -> list[str]:
    """CAP-02 - ``count`` extra students inside ``tenant_id``.

    One student per enrollment, because the open-enrollment invariant
    (ADR-029 §6.5) allows a single open enrollment per student. Nothing else
    about them is meaningful: they exist so a page can have more rows than a
    limit.
    """
    ids = [f"student-p{i:02d}" for i in range(count)]
    session = Session(engine)
    try:
        session.add_all([
            Student(
                id=student_id, school_id=tenant_id,
                student_code=f"S-P{i:02d}", first_name="Paged",
                last_name=f"Student {i:02d}", gender=Gender.MALE,
                enrollment_date=date(2026, 1, 1),
            )
            for i, student_id in enumerate(ids)
        ])
        session.commit()
    finally:
        session.close()
    return ids


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_enrollments.db"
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
            role = role_repo.get_by_name(f"role-{tenant_id}")
            if role is None:
                role = Role.create(
                    name=f"role-{tenant_id}",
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


ADMIN_CODES = ("enrollments.view", "enrollments.create", "enrollments.update")


class TestEnrollmentsAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/enrollments").status_code == 401
        assert client.post("/enrollments", json=ENROLLMENT_PAYLOAD).status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _login(client, "viewer@example.com", "password1")
        token = _switch(client, token, SCHOOL_A)
        assert client.get("/enrollments", headers=_auth(token)).status_code == 403

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "reader@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("enrollments.view",),
        )
        token = _login(client, "reader@example.com", "password1")
        token = _switch(client, token, SCHOOL_A)
        resp = client.post("/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 403

    def test_requires_update_permission_for_state_changes(self, client, test_engine):
        _provision_user(
            test_engine, "creator@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("enrollments.view", "enrollments.create"),
        )
        _provision_academic_chain(test_engine, SCHOOL_A, "1")
        token = _login(client, "creator@example.com", "password1")
        token = _switch(client, token, SCHOOL_A)
        created = client.post("/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token))
        assert created.status_code == 201, created.text
        enrollment_id = created.json()["id"]
        resp = client.post(
            f"/enrollments/{enrollment_id}/activate", headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_group_placement_is_a_mutation_and_needs_update(
        self, client, test_engine,
    ):
        """ACT-30 — placing a student in a group is a WRITE. Being able to read
        enrollments, and even to create them, does not authorize it: both
        routes are gated on ``enrollments.update`` server-side, so no amount of
        frontend narrowing can stand in for the check."""
        _provision_user(
            test_engine, "clerk@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("enrollments.view", "enrollments.create"),
        )
        _provision_academic_chain(test_engine, SCHOOL_A, "1")
        # A real, compatible destination: the refusal must come from the
        # permission gate, not from a missing group.
        _provision_sibling_group(test_engine, SCHOOL_A, "group-1d")
        token = _login(client, "clerk@example.com", "password1")
        token = _switch(client, token, SCHOOL_A)
        created = client.post(
            "/enrollments",
            json={**ENROLLMENT_PAYLOAD, "group_id": None,
                  "initial_status": "WAITING_PLACEMENT"},
            headers=_auth(token),
        )
        assert created.status_code == 201, created.text
        enrollment_id = created.json()["id"]
        assert client.post(
            f"/enrollments/{enrollment_id}/assign-group",
            json={"group_id": "group-1d"}, headers=_auth(token),
        ).status_code == 403
        assert client.post(
            f"/enrollments/{enrollment_id}/transfer-group",
            json={"group_id": "group-1d"}, headers=_auth(token),
        ).status_code == 403
        # Refused, and nothing moved.
        assert client.get(
            f"/enrollments/{enrollment_id}", headers=_auth(token),
        ).json()["group_id"] is None


class TestEnrollmentsLifecycle:
    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        # ACADEMIC-01: a real academic chain must exist for the reference
        # validator to resolve (subject/program/curriculum/level/group).
        _provision_academic_chain(test_engine, SCHOOL_A, "1")
        # ACT-30: assignment/transfer destinations are validated server-side,
        # so the lifecycle tests need a real second group on the same chain.
        _provision_sibling_group(test_engine, SCHOOL_A, "group-1d")
        token = _login(client, "admin@example.com", "password1")
        token = _switch(client, token, SCHOOL_A)
        return client, token

    def _create(self, client, token, **overrides):
        payload = {**ENROLLMENT_PAYLOAD, **overrides}
        resp = client.post("/enrollments", json=payload, headers=_auth(token))
        assert resp.status_code == 201, resp.text
        return resp.json()

    def test_create_enrollment(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        assert enrollment["status"] == "PENDING"
        assert enrollment["version"] == 1
        assert enrollment["group_id"] == "group-1"
        assert enrollment["current_group_id"] == "group-1"
        assert enrollment["school_id"] == SCHOOL_A
        assert enrollment["tenant_id"] == SCHOOL_A
        assert enrollment["subject_id"] == "subject-1"
        assert enrollment["level_code"] == "L1"

    def test_create_without_group_waiting_placement(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(
            client, token, group_id=None, initial_status="WAITING_PLACEMENT",
        )
        assert enrollment["status"] == "WAITING_PLACEMENT"
        assert enrollment["group_id"] is None

    def test_create_rejects_invalid_initial_status(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post(
            "/enrollments",
            json={**ENROLLMENT_PAYLOAD, "initial_status": "ACTIVE"},
            headers=_auth(token),
        )
        assert resp.status_code == 422

    def test_get_and_list(self, admin_ctx):
        client, token = admin_ctx
        created = self._create(client, token)
        resp = client.get(f"/enrollments/{created['id']}", headers=_auth(token))
        assert resp.status_code == 200
        assert resp.json()["id"] == created["id"]

        resp = client.get("/enrollments", headers=_auth(token))
        assert len(resp.json()) == 1

        resp = client.get("/enrollments?status=PENDING", headers=_auth(token))
        assert len(resp.json()) == 1
        resp = client.get("/enrollments?status=ACTIVE", headers=_auth(token))
        assert len(resp.json()) == 0
        resp = client.get("/enrollments?status=BOGUS", headers=_auth(token))
        assert resp.status_code == 422

        resp = client.get("/enrollments?student_id=student-1", headers=_auth(token))
        assert len(resp.json()) == 1

    def test_activate_requires_group_422(self, admin_ctx):
        """Legacy parity: activate without a group was 422 (GroupRequired)."""
        client, token = admin_ctx
        enrollment = self._create(client, token, group_id=None)
        resp = client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_assign_group_then_activate(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token, group_id=None)
        resp = client.post(
            f"/enrollments/{enrollment['id']}/assign-group",
            json={"group_id": "group-1d"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["group_id"] == "group-1d"
        assert resp.json()["status"] == "PENDING"
        assert resp.json()["version"] == 2

        resp = client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "ACTIVE"
        assert resp.json()["version"] == 3

    def test_reassign_group_stay_active(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/assign-group",
            json={"group_id": "group-1d"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["group_id"] == "group-1d"
        assert resp.json()["status"] == "ACTIVE"

    def test_pause_resume_cycle(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )

        resp = client.post(
            f"/enrollments/{enrollment['id']}/pause", headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "PAUSED"

        resp = client.post(
            f"/enrollments/{enrollment['id']}/resume", headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "ACTIVE"

    def test_resume_from_pending_conflicts(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        resp = client.post(
            f"/enrollments/{enrollment['id']}/resume", headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_complete_from_active(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/complete", headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "COMPLETED"



    def test_promote(self, admin_ctx):
        """ADR-029 §7.2 — promote is terminal; no re-enrollment row."""
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/promote",
            json={"next_level_code": "L2", "next_level_name": "Level Two"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "PROMOTED"
        assert resp.json()["id"] == enrollment["id"]

        enrollments = client.get("/enrollments", headers=_auth(token)).json()
        assert len(enrollments) == 1

    def test_withdraw(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/withdraw",
            json={"reason": "left school"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "WITHDRAWN"

    def test_fail(self, admin_ctx):
        """ADR-029 §7.2 — fail is terminal; no re-enrollment row."""
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/fail",
            json={"reason": "academic"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "FAILED"
        assert resp.json()["id"] == enrollment["id"]

        enrollments = client.get("/enrollments", headers=_auth(token)).json()
        assert len(enrollments) == 1

    def test_cancel_on_active_dispatches_withdraw(self, admin_ctx):
        """ADR-029 §7.4 accepted equivalence: active-cancel -> WITHDRAWN."""
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/cancel",
            json={"reason": "cancelled while active"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "WITHDRAWN"

    def test_cancel_on_pending(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        resp = client.post(
            f"/enrollments/{enrollment['id']}/cancel", json={}, headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "CANCELLED"

    def test_transfer_group_terminal(self, admin_ctx):
        """ADR-029 §7.2 — transfer-group is terminal; no re-enrollment row."""
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/transfer-group",
            json={"group_id": "group-1d"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["id"] == enrollment["id"]
        assert resp.json()["status"] == "TRANSFERRED"
        assert len(client.get("/enrollments", headers=_auth(token)).json()) == 1

    def test_duplicate_open_enrollment_conflicts(self, admin_ctx):
        client, token = admin_ctx
        self._create(client, token)
        resp = client.post("/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 409, resp.text

    def test_invalid_transition_conflicts(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/cancel", json={}, headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_not_found(self, admin_ctx):
        client, token = admin_ctx
        assert client.get("/enrollments/nope", headers=_auth(token)).status_code == 404
        resp = client.post(
            "/enrollments/nope/activate", headers=_auth(token),
        )
        assert resp.status_code == 404


class TestEnrollmentsTenantIsolation:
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
        _provision_academic_chain(test_engine, SCHOOL_A, "1")
        _provision_academic_chain(test_engine, SCHOOL_B, "2")
        token_a = _switch(client, _login(client, "admin-a@example.com", "password1"), SCHOOL_A)
        token_b = _switch(client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B)
        return client, token_a, token_b

    def test_cross_tenant_read_is_forbidden(self, two_tenants):
        client, token_a, token_b = two_tenants
        resp = client.post("/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token_a))
        enrollment_id = resp.json()["id"]

        assert client.get(
            f"/enrollments/{enrollment_id}", headers=_auth(token_b),
        ).status_code == 403
        assert client.post(
            f"/enrollments/{enrollment_id}/activate", headers=_auth(token_b),
        ).status_code == 403

    def test_list_is_tenant_scoped(self, two_tenants):
        client, token_a, token_b = two_tenants
        client.post("/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token_a))
        client.post(
            "/enrollments", json=_tenant_payload("2"),
            headers=_auth(token_b),
        )
        resp_a = client.get("/enrollments", headers=_auth(token_a)).json()
        resp_b = client.get("/enrollments", headers=_auth(token_b)).json()
        assert [e["student_id"] for e in resp_a] == ["student-1"]
        assert [e["student_id"] for e in resp_b] == ["student-2"]

    def test_open_invariant_is_per_tenant(self, two_tenants):
        client, token_a, token_b = two_tenants
        assert client.post(
            "/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token_a),
        ).status_code == 201
        # same student+subject in another tenant is allowed
        assert client.post(
            "/enrollments", json=_tenant_payload("2"), headers=_auth(token_b),
        ).status_code == 201
        # duplicate in tenant B is rejected
        assert client.post(
            "/enrollments", json=_tenant_payload("2"), headers=_auth(token_b),
        ).status_code == 409


class TestEnrollmentAcademicIntegrity:
    """ACADEMIC-01 (P0-1/P0-2/P0-4) — the backend is authoritative: an
    enrollment must never combine unrelated academic entities. The chain
    provisioned for tenant-a is subject-1 → program-1 → curriculum-1 → L1,
    plus a second program-2 → curriculum-2 → level-2 for negative cases.
    """

    @pytest.fixture
    def ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        _provision_academic_chain(test_engine, SCHOOL_A, "1")
        _provision_academic_chain(test_engine, SCHOOL_B, "2")
        _provision_alternate_chain(test_engine, SCHOOL_A)
        token = _switch(client, _login(client, "admin@example.com", "password1"), SCHOOL_A)
        return client, token

    def test_valid_enrollment_succeeds(self, ctx):
        client, token = ctx
        resp = client.post("/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 201, resp.text

    def test_wrong_subject_rejected(self, ctx):
        client, token = ctx
        # subject-alt is a same-tenant subject that group-1 does not belong to.
        resp = client.post(
            "/enrollments",
            json={**ENROLLMENT_PAYLOAD, "subject_id": "subject-alt"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text
        assert resp.json().get("code") == "VALIDATION", resp.text
        assert "does not belong to subject" in resp.json().get("message", ""), resp.text

    def test_wrong_program_rejected(self, ctx):
        client, token = ctx
        # level-1 belongs to program-1 (via curriculum-1); pairing program-alt
        # with level-1 fails the level↔program consistency check.
        resp = client.post(
            "/enrollments",
            json={**ENROLLMENT_PAYLOAD, "program_id": "program-alt"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text
        assert resp.json().get("code") == "VALIDATION", resp.text
        assert "does not belong to program" in resp.json().get("message", ""), resp.text

    def test_wrong_curriculum_level_rejected(self, ctx):
        client, token = ctx
        # level-alt belongs to curriculum-alt (program-alt); using it under
        # program-1 fails the level↔program consistency check.
        resp = client.post(
            "/enrollments",
            json={**ENROLLMENT_PAYLOAD, "level_id": "level-alt",
                  "level_code": "L-ALT", "level_name": "Level Alt"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text
        assert "does not belong to program" in resp.json().get("message", ""), resp.text

    def test_wrong_level_for_group_rejected(self, ctx):
        client, token = ctx
        # level-1b is a sibling of level-1 within program-1's curriculum, so
        # the level→program check passes but group-1 (level-1-scoped) fails
        # the group↔level consistency check.
        resp = client.post(
            "/enrollments",
            json={**ENROLLMENT_PAYLOAD, "level_id": "level-1b",
                  "level_code": "L1B", "level_name": "Level 1B"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text
        assert "does not belong to level" in resp.json().get("message", ""), resp.text

    def test_level_code_denormalization_mismatch_rejected(self, ctx):
        client, token = ctx
        resp = client.post(
            "/enrollments",
            json={**ENROLLMENT_PAYLOAD, "level_code": "L9"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text
        assert "does not match" in resp.json().get("message", "")

    def test_cross_tenant_student_rejected(self, ctx):
        client, token = ctx
        # student-2 belongs to tenant-B; tenant-A enrollment must reject.
        resp = client.post(
            "/enrollments",
            json={**ENROLLMENT_PAYLOAD, "student_id": "student-2"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text
        assert "Student" in resp.json().get("message", "")

    def test_duplicate_enrollment_returns_readable_conflict(self, ctx):
        client, token = ctx
        assert client.post(
            "/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token),
        ).status_code == 201
        resp = client.post(
            "/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token),
        )
        assert resp.status_code == 409
        body = resp.json()
        assert body["code"] == "CONFLICT"
        # P0-4: the generic 'Request failed (409)' must never reach the user.
        assert "Request failed" not in body["message"]
        assert "already enrolled" in body["message"]
class TestEnrollmentGroupAssignmentIntegrity:
    """ACT-30 (T-4/T-5) — ACADEMIC-01 applies to ``assign-group`` too, not
    only to creation.

    The academic coordinates used for the check are read from the *persisted*
    enrollment, never from the request body, so a client cannot restate its
    own context to make an incompatible group acceptable. Frontend narrowing
    of the group picker is a convenience; this is the rule.

    Chains available here: subject-1/program-1/level-1 (group-1, group-1d),
    a sibling level-1b group, an unrelated subject-alt/program-alt/level-alt
    group, and group-2 inside tenant-B.
    """

    @pytest.fixture
    def ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        _provision_academic_chain(test_engine, SCHOOL_A, "1")
        _provision_academic_chain(test_engine, SCHOOL_B, "2")
        _provision_alternate_chain(test_engine, SCHOOL_A)
        _provision_sibling_group(test_engine, SCHOOL_A, "group-1d")
        _provision_group(
            test_engine, SCHOOL_A, "group-lvl1b",
            "subject-1", "program-1", "level-1b",
        )
        _provision_group(
            test_engine, SCHOOL_A, "group-alt",
            "subject-alt", "program-alt", "level-alt",
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        return client, token

    @staticmethod
    def _enrollment(client, token, **overrides) -> dict:
        payload = {**ENROLLMENT_PAYLOAD, **overrides}
        resp = client.post("/enrollments", json=payload, headers=_auth(token))
        assert resp.status_code == 201, resp.text
        return resp.json()

    @staticmethod
    def _assign(client, token, enrollment_id: str, group_id: str):
        return client.post(
            f"/enrollments/{enrollment_id}/assign-group",
            json={"group_id": group_id}, headers=_auth(token),
        )

    @staticmethod
    def _transfer(client, token, enrollment_id: str, group_id: str):
        return client.post(
            f"/enrollments/{enrollment_id}/transfer-group",
            json={"group_id": group_id}, headers=_auth(token),
        )

    def test_assignment_to_a_compatible_group_succeeds(self, ctx):
        client, token = ctx
        enrollment = self._enrollment(client, token, group_id=None)
        resp = self._assign(client, token, enrollment["id"], "group-1d")
        assert resp.status_code == 200, resp.text
        assert resp.json()["group_id"] == "group-1d"

    def test_assignment_to_an_unknown_group_is_rejected(self, ctx):
        client, token = ctx
        enrollment = self._enrollment(client, token, group_id=None)
        resp = self._assign(client, token, enrollment["id"], "group-does-not-exist")
        assert resp.status_code == 400, resp.text
        assert resp.json()["code"] == "VALIDATION"
        assert "not found in tenant" in resp.json()["message"]

    def test_assignment_to_a_cross_tenant_group_is_rejected(self, ctx):
        """group-2 exists, but inside tenant-B."""
        client, token = ctx
        enrollment = self._enrollment(client, token, group_id=None)
        resp = self._assign(client, token, enrollment["id"], "group-2")
        assert resp.status_code == 400, resp.text
        assert resp.json()["code"] == "VALIDATION"
        assert "not found in tenant" in resp.json()["message"]

    def test_assignment_to_another_subject_is_rejected(self, ctx):
        client, token = ctx
        enrollment = self._enrollment(client, token, group_id=None)
        resp = self._assign(client, token, enrollment["id"], "group-alt")
        assert resp.status_code == 400, resp.text
        assert "does not belong to subject" in resp.json()["message"]

    def test_assignment_to_a_sibling_level_group_is_rejected(self, ctx):
        """Same subject and program, different level — still incompatible."""
        client, token = ctx
        enrollment = self._enrollment(client, token, group_id=None)
        resp = self._assign(client, token, enrollment["id"], "group-lvl1b")
        assert resp.status_code == 400, resp.text
        assert "does not belong to level" in resp.json()["message"]

    def test_reassignment_of_an_active_enrollment_is_validated_too(self, ctx):
        client, token = ctx
        enrollment = self._enrollment(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = self._assign(client, token, enrollment["id"], "group-lvl1b")
        assert resp.status_code == 400, resp.text
        assert client.get(
            f"/enrollments/{enrollment['id']}", headers=_auth(token),
        ).json()["group_id"] == "group-1"

    def test_a_rejected_assignment_invents_no_group_row(self, ctx, test_engine):
        """T-23 — the enrollment side never creates a group: a rejected
        assignment must leave the group table exactly as it was."""
        client, token = ctx
        enrollment = self._enrollment(client, token, group_id=None)
        with test_engine.connect() as conn:
            before = conn.execute(text("SELECT count(*) FROM groups")).scalar()
        assert self._assign(
            client, token, enrollment["id"], "group-does-not-exist",
        ).status_code == 400
        with test_engine.connect() as conn:
            after = conn.execute(text("SELECT count(*) FROM groups")).scalar()
        assert after == before

    def test_a_rejected_assignment_does_not_bump_the_version(self, ctx):
        client, token = ctx
        enrollment = self._enrollment(client, token, group_id=None)
        assert self._assign(
            client, token, enrollment["id"], "group-alt",
        ).status_code == 400
        current = client.get(
            f"/enrollments/{enrollment['id']}", headers=_auth(token),
        ).json()
        assert current["version"] == enrollment["version"]
        assert current["group_id"] is None

    def test_transfer_to_an_unknown_group_is_rejected(self, ctx):
        client, token = ctx
        enrollment = self._enrollment(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = self._transfer(client, token, enrollment["id"], "group-nope")
        assert resp.status_code == 400, resp.text
        assert resp.json()["code"] == "VALIDATION"

    def test_transfer_to_a_cross_tenant_group_is_rejected(self, ctx):
        client, token = ctx
        enrollment = self._enrollment(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = self._transfer(client, token, enrollment["id"], "group-2")
        assert resp.status_code == 400, resp.text
        assert client.get(
            f"/enrollments/{enrollment['id']}", headers=_auth(token),
        ).json()["status"] == "ACTIVE"

    def test_transfer_across_academic_chains_is_allowed(self, ctx):
        """ADR-029 §7.2 boundary, recorded deliberately: a *terminal* transfer
        may point at a group on a different subject/level — that is what a
        transfer is for. Only existence and tenancy are enforced. Assignment
        (stay-active) is the operation that must stay on the same chain."""
        client, token = ctx
        enrollment = self._enrollment(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = self._transfer(client, token, enrollment["id"], "group-alt")
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "TRANSFERRED"


class TestEnrollmentsGroupRoster:
    """ACT-10 (E-5) - ``?group_id=`` makes a group roster one bounded server
    query instead of a client scan over every enrollment.

    A roster is CURRENT membership: the enrollments whose current group is the
    group asked for. Membership a later assignment closed lives on in
    ``enrollment_group_assignments`` as history and is never a roster row.

    Nothing here compares a roster length against a capacity: group capacity
    and demand thresholds are NOT_DECIDED (G-2, G-7), and a count is not an
    occupancy check.
    """

    @pytest.fixture
    def roster(self, client, test_engine):
        _provision_user(
            test_engine, "admin-a@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        _provision_academic_chain(test_engine, SCHOOL_A, "1")
        _provision_roster_fixtures(test_engine, SCHOOL_A)
        token = _switch(
            client, _login(client, "admin-a@example.com", "password1"), SCHOOL_A,
        )
        # student-1 -> group-1, student-1b -> group-1b, student-1c -> no group.
        ids: dict[str, str] = {}
        for suffix, group_id in (("1", "group-1"), ("1b", "group-1b"), ("1c", None)):
            payload = {**ENROLLMENT_PAYLOAD, "student_id": f"student-{suffix}"}
            if group_id is None:
                payload.pop("group_id")
            else:
                payload["group_id"] = group_id
            resp = client.post("/enrollments", json=payload, headers=_auth(token))
            assert resp.status_code == 201, resp.text
            ids[suffix] = resp.json()["id"]
        return client, token, ids

    @staticmethod
    def _students_in(client, token, group_id: str) -> list[str]:
        resp = client.get(
            "/enrollments", params={"group_id": group_id}, headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        return sorted(e["student_id"] for e in resp.json())

    def test_filter_returns_only_that_groups_roster(self, roster):
        client, token, _ = roster
        assert self._students_in(client, token, "group-1") == ["student-1"]
        assert self._students_in(client, token, "group-1b") == ["student-1b"]

    def test_omitting_the_filter_is_unchanged(self, roster):
        client, token, _ = roster
        resp = client.get("/enrollments", headers=_auth(token))
        assert resp.status_code == 200, resp.text
        # Every enrollment in the tenant, including the one with no group.
        assert sorted(e["student_id"] for e in resp.json()) == [
            "student-1", "student-1b", "student-1c",
        ]

    def test_group_with_no_enrollments_is_an_empty_roster(self, roster):
        client, token, _ = roster
        assert self._students_in(client, token, "group-1e") == []

    def test_unknown_group_is_an_empty_roster_not_an_error(self, roster):
        client, token, _ = roster
        resp = client.get(
            "/enrollments", params={"group_id": "no-such-group"},
            headers=_auth(token),
        )
        # A roster filter narrows a list; it never turns a missing group into
        # a 404, which would confirm which ids exist.
        assert resp.status_code == 200, resp.text
        assert resp.json() == []

    def test_enrollment_without_a_group_is_in_no_roster(self, roster):
        client, token, ids = roster
        for group_id in ("group-1", "group-1b", "group-1e"):
            body = client.get(
                "/enrollments", params={"group_id": group_id},
                headers=_auth(token),
            ).json()
            assert ids["1c"] not in [e["id"] for e in body]

    def test_reassignment_moves_the_roster_and_keeps_history(self, roster, test_engine):
        client, token, ids = roster
        resp = client.post(
            f"/enrollments/{ids['1']}/assign-group",
            json={"group_id": "group-1b"}, headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        # The roster follows the current group; the closed membership does not
        # linger in the old group.
        assert self._students_in(client, token, "group-1") == []
        assert self._students_in(client, token, "group-1b") == [
            "student-1", "student-1b",
        ]
        # History is still there - it is just not a roster (E-5).
        session = Session(test_engine)
        try:
            rows = session.execute(
                text(
                    "SELECT group_id, ended_at FROM enrollment_group_assignments "
                    "WHERE enrollment_id = :eid ORDER BY assigned_at"
                ),
                {"eid": ids["1"]},
            ).all()
        finally:
            session.close()
        assert [r[0] for r in rows] == ["group-1", "group-1b"]
        assert rows[0][1] is not None, "the superseded assignment must be closed"
        assert rows[1][1] is None, "the current assignment must stay open"
class TestEnrollmentsGroupRosterTenantIsolation:
    """ACT-10 - the roster filter narrows; it never widens tenant scope.

    The repository stays tenant-scoped (ID-008A F4), so a group id belonging
    to another tenant matches nothing. That is deliberately indistinguishable
    from an id that does not exist: an existence signal here would let a
    principal probe another tenant's group ids through a read they are
    otherwise permitted to make.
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
        _provision_academic_chain(test_engine, SCHOOL_A, "1")
        _provision_academic_chain(test_engine, SCHOOL_B, "2")
        token_a = _switch(
            client, _login(client, "admin-a@example.com", "password1"), SCHOOL_A,
        )
        token_b = _switch(
            client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B,
        )
        assert client.post(
            "/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token_a),
        ).status_code == 201
        assert client.post(
            "/enrollments", json=_tenant_payload("2"), headers=_auth(token_b),
        ).status_code == 201
        return client, token_a, token_b

    def test_roster_is_tenant_scoped(self, two_tenants):
        client, token_a, token_b = two_tenants
        own_a = client.get(
            "/enrollments", params={"group_id": "group-1"}, headers=_auth(token_a),
        ).json()
        own_b = client.get(
            "/enrollments", params={"group_id": "group-2"}, headers=_auth(token_b),
        ).json()
        assert [e["student_id"] for e in own_a] == ["student-1"]
        assert [e["student_id"] for e in own_b] == ["student-2"]

    def test_group_from_another_tenant_yields_nothing(self, two_tenants):
        client, token_a, token_b = two_tenants
        # group-2 really exists - in tenant B. Tenant A must not learn that.
        resp = client.get(
            "/enrollments", params={"group_id": "group-2"}, headers=_auth(token_a),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json() == []
        # ...and symmetrically for tenant B against tenant A's group.
        resp = client.get(
            "/enrollments", params={"group_id": "group-1"}, headers=_auth(token_b),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json() == []

    def test_cross_tenant_roster_is_indistinguishable_from_a_missing_group(
        self, two_tenants,
    ):
        client, token_a, _ = two_tenants
        foreign = client.get(
            "/enrollments", params={"group_id": "group-2"}, headers=_auth(token_a),
        )
        absent = client.get(
            "/enrollments", params={"group_id": "group-nowhere"},
            headers=_auth(token_a),
        )
        assert (foreign.status_code, foreign.json()) == (absent.status_code, absent.json())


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


def _enrollment_reads(captured) -> list[tuple[str, object]]:
    """The SELECTs the request ran against ``enrollments``.

    ``enrollment_group_assignments`` is a different table and is deliberately
    not matched: assignment history is not a list read.
    """
    return [
        (statement, parameters)
        for statement, parameters in captured
        if statement.lstrip().upper().startswith("SELECT")
        and "FROM enrollments" in statement
    ]


def _bound(parameters) -> list:
    """Bound values of one statement, driver paramstyle agnostic."""
    if isinstance(parameters, dict):
        return list(parameters.values())
    if isinstance(parameters, (list, tuple)):
        return list(parameters)
    return [parameters]


class TestEnrollmentsPagination:
    """CAP-02 - ``GET /enrollments`` is one bounded page resolved by SQL.

    The response contract is untouched: still a bare JSON array, with no
    envelope and no total count (none was ever exposed here). ``limit`` and
    ``offset`` are the pilot pagination parameters (ADR-043) already used by
    ``GET /students`` and ``GET /sessions``.

    No filter vocabulary is added: the three filters are exactly the ones this
    route already resolved, with the same first-supplied-wins order. A page
    length is not an occupancy or capacity figure - group capacity and demand
    thresholds stay NOT_DECIDED (G-2, G-7).
    """

    SMALL = 6
    OVER_DEFAULT = 22  # more rows than the ADR-043 default limit of 20

    def _seed(self, client, test_engine, count: int):
        _provision_user(
            test_engine, "admin-a@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        _provision_academic_chain(test_engine, SCHOOL_A, "1")
        student_ids = _provision_paging_students(test_engine, SCHOOL_A, count)
        token = _switch(
            client, _login(client, "admin-a@example.com", "password1"), SCHOOL_A,
        )
        ids = []
        for student_id in student_ids:
            resp = client.post(
                "/enrollments",
                json={**ENROLLMENT_PAYLOAD, "student_id": student_id},
                headers=_auth(token),
            )
            assert resp.status_code == 201, resp.text
            ids.append(resp.json()["id"])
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
        resp = client.get("/enrollments", params=params, headers=_auth(token))
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert isinstance(body, list), "the response shape stays a bare list"
        return body

    @classmethod
    def _ids(cls, client, token, **params) -> list[str]:
        return [e["id"] for e in cls._page(client, token, **params)]

    def test_default_page_is_bounded(self, over_default):
        client, token, ids = over_default
        assert len(ids) == self.OVER_DEFAULT
        # No parameter at all: the route answers with the ADR-043 default of
        # 20 rows instead of the whole tenant collection.
        assert len(self._ids(client, token)) == 20

    def test_the_default_bound_is_not_the_tenant_total(self, over_default):
        client, token, ids = over_default
        assert len(self._ids(client, token, limit=100)) == len(ids)

    def test_explicit_limit_bounds_the_page(self, small):
        client, token, ids = small
        assert len(self._ids(client, token, limit=1)) == 1
        assert len(self._ids(client, token, limit=4)) == 4
        assert len(self._ids(client, token, limit=100)) == len(ids)

    def test_explicit_offset_walks_one_stable_order(self, small):
        client, token, ids = small
        reference = self._ids(client, token, limit=100)
        assert sorted(reference) == sorted(ids)
        for offset in range(len(reference) + 2):
            assert self._ids(client, token, limit=2, offset=offset) == (
                reference[offset : offset + 2]
            ), offset

    def test_pages_neither_repeat_nor_drop_a_row(self, small):
        client, token, ids = small
        walked: list[str] = []
        for offset in range(0, len(ids) + 2, 2):
            walked.extend(self._ids(client, token, limit=2, offset=offset))
        assert walked == self._ids(client, token, limit=100)
        assert len(set(walked)) == len(ids)

    def test_offset_past_the_end_is_an_empty_page(self, small):
        client, token, ids = small
        assert self._ids(client, token, offset=len(ids)) == []
        assert self._ids(client, token, limit=100, offset=1000) == []

    def test_pagination_bounds_are_validated(self, small):
        client, token, _ = small
        for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}):
            resp = client.get("/enrollments", params=params, headers=_auth(token))
            assert resp.status_code == 422, (params, resp.text)

    def test_pagination_applies_after_the_status_filter(self, small):
        client, token, ids = small
        activated = sorted(ids[:3])
        for enrollment_id in activated:
            resp = client.post(
                f"/enrollments/{enrollment_id}/activate", headers=_auth(token),
            )
            assert resp.status_code == 200, resp.text
        # The filter selects 3 of 6 and the page is a page of THOSE 3 - not a
        # filtered slice of the first rows of the tenant.
        roster = self._ids(client, token, status="ACTIVE", limit=100)
        assert sorted(roster) == activated
        assert self._ids(client, token, status="ACTIVE", limit=2) == roster[:2]
        assert self._ids(
            client, token, status="ACTIVE", limit=2, offset=2,
        ) == roster[2:]
        # A bounded page of the complement stays in the complement.
        pending = self._ids(client, token, status="PENDING", limit=2)
        assert len(pending) == 2
        assert set(pending).isdisjoint(activated)

    def test_pagination_applies_after_the_group_filter(self, small, test_engine):
        client, token, ids = small
        _provision_sibling_group(test_engine, SCHOOL_A, "group-1b")
        moved = sorted(ids[:3])
        for enrollment_id in moved:
            resp = client.post(
                f"/enrollments/{enrollment_id}/assign-group",
                json={"group_id": "group-1b"}, headers=_auth(token),
            )
            assert resp.status_code == 200, resp.text
        roster = self._ids(client, token, group_id="group-1b", limit=100)
        assert sorted(roster) == moved
        assert self._ids(client, token, group_id="group-1b", limit=2) == roster[:2]
        assert self._ids(
            client, token, group_id="group-1b", limit=2, offset=2,
        ) == roster[2:]

    def test_pagination_applies_after_the_student_filter(self, small):
        client, token, _ = small
        assert len(self._ids(client, token, student_id="student-p00", limit=100)) == 1
        assert len(self._ids(client, token, student_id="student-p00", limit=1)) == 1
        # The offset walks that one row, not the tenant's first rows.
        assert self._ids(client, token, student_id="student-p00", offset=1) == []

    def test_existing_filter_semantics_are_unchanged(self, small):
        client, token, ids = small
        # Still alternatives, first-supplied-wins in the order group_id,
        # status, student_id: a group_id matching nothing wins over a status
        # matching every row.
        assert self._ids(
            client, token, group_id="no-such-group", status="PENDING",
        ) == []
        # An invalid status is still a 422, before any paging happens.
        resp = client.get(
            "/enrollments", params={"status": "NOPE", "limit": 2},
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text
        # And the unfiltered page still returns this tenant's own rows.
        assert set(self._ids(client, token, limit=100)) == set(ids)

    def test_pagination_does_not_bypass_the_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        resp = client.get(
            "/enrollments", params={"limit": 1, "offset": 0}, headers=_auth(token),
        )
        assert resp.status_code == 403, resp.text
        # ...and an unauthenticated paged read is still a 401.
        assert client.get(
            "/enrollments", params={"limit": 1, "offset": 0},
        ).status_code == 401

    def test_the_page_is_resolved_by_sql(self, small, test_engine):
        client, token, _ = small
        with _captured_sql(test_engine) as captured:
            assert len(self._ids(client, token, limit=2, offset=1)) == 2
        reads = _enrollment_reads(captured)
        assert len(reads) == 1, f"the page must be ONE bounded read, got {len(reads)}"
        statement, parameters = reads[0]
        upper = statement.upper()
        assert "LIMIT" in upper and "OFFSET" in upper, statement
        # The bound travelled to the database as the last two parameters.
        assert _bound(parameters)[-2:] == [2, 1], parameters
        assert "TENANT_ID" in upper, statement

    def test_no_read_of_enrollments_is_unbounded(self, small, test_engine):
        """Whatever the filter, the list never materializes the tenant."""
        client, token, _ = small
        for params in (
            {},
            {"limit": 3},
            {"limit": 3, "offset": 2},
            {"status": "PENDING", "limit": 2},
            {"student_id": "student-p00"},
            {"group_id": "group-1", "limit": 2},
        ):
            with _captured_sql(test_engine) as captured:
                resp = client.get(
                    "/enrollments", params=params, headers=_auth(token),
                )
            assert resp.status_code == 200, resp.text
            reads = _enrollment_reads(captured)
            assert reads, params
            for statement, _parameters in reads:
                upper = statement.upper()
                assert "LIMIT" in upper, (params, statement)
                assert "TENANT_ID" in upper, (params, statement)


class TestEnrollmentsPaginationTenantIsolation:
    """CAP-02 - a page is a page of the caller's tenant only.

    Tenant scope stays the repository's (ADR-027 / ID-008A F4): it is applied
    inside the same statement as ``LIMIT``/``OFFSET``, so no offset can walk
    off the end of one tenant and into another, and a filter naming another
    tenant's row matches nothing instead of confirming it exists.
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
        _provision_academic_chain(test_engine, SCHOOL_A, "1")
        _provision_academic_chain(test_engine, SCHOOL_B, "2")
        token_a = _switch(
            client, _login(client, "admin-a@example.com", "password1"), SCHOOL_A,
        )
        token_b = _switch(
            client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B,
        )
        assert client.post(
            "/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token_a),
        ).status_code == 201
        assert client.post(
            "/enrollments", json=_tenant_payload("2"), headers=_auth(token_b),
        ).status_code == 201
        return client, token_a, token_b

    @staticmethod
    def _students(client, token, **params) -> list[str]:
        resp = client.get("/enrollments", params=params, headers=_auth(token))
        assert resp.status_code == 200, resp.text
        return sorted(e["student_id"] for e in resp.json())

    def test_a_page_holds_only_the_callers_rows(self, two_tenants):
        client, token_a, token_b = two_tenants
        assert self._students(client, token_a, limit=100) == ["student-1"]
        assert self._students(client, token_b, limit=100) == ["student-2"]

    def test_no_offset_reaches_another_tenants_rows(self, two_tenants):
        client, token_a, token_b = two_tenants
        for offset in (1, 2, 50):
            assert self._students(client, token_a, limit=100, offset=offset) == []
            assert self._students(client, token_b, limit=100, offset=offset) == []

    def test_a_paged_filter_on_another_tenants_row_yields_nothing(self, two_tenants):
        client, token_a, token_b = two_tenants
        # student-2 and group-2 really exist - in tenant B. Tenant A must not
        # learn that from a paged read.
        assert self._students(
            client, token_a, student_id="student-2", limit=100,
        ) == []
        assert self._students(client, token_a, group_id="group-2", limit=100) == []
        assert self._students(
            client, token_b, student_id="student-1", limit=100,
        ) == []
        assert self._students(client, token_b, group_id="group-1", limit=100) == []

    def test_the_tenant_predicate_shares_the_bounded_statement(
        self, two_tenants, test_engine,
    ):
        client, token_a, _ = two_tenants
        with _captured_sql(test_engine) as captured:
            resp = client.get(
                "/enrollments", params={"limit": 5, "offset": 0},
                headers=_auth(token_a),
            )
        assert resp.status_code == 200, resp.text
        reads = _enrollment_reads(captured)
        assert len(reads) == 1
        statement, parameters = reads[0]
        upper = statement.upper()
        assert "TENANT_ID" in upper and "LIMIT" in upper, statement
        assert SCHOOL_A in _bound(parameters), parameters

