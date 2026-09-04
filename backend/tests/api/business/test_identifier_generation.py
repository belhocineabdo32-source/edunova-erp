"""EDUNOVA Identifier System — RATIFIED generation API tests.

Covers:
* Enrollment ``ENR-YYYY-NNNNNN`` automatic generation, uniqueness, isolation.
* Group ``EN-<SUBJECT>-<SEGMENT>-<LEVEL>-G<NN>`` generation with the
  RATIFIED canonical **Subject token** (``EN``/``FR``/``AR`` — never
  derived from ``subject.code``/``subject.name``), unresolved-token
  rejection, the RATIFIED sequence scope (Tenant + Subject + Segment +
  Level), tenant isolation, invalid-segment rejection, manual-injection
  protection, legacy/manual group path, and operational-code immutability.
* Fallback protection: ``Subject.code = "Eng"`` must never produce
  ``ENG-K-L2-G01``.
* Student ``STU-YYYY-NNNNNN`` generation and legacy preservation are
  covered in test_students_api (expandable here for completeness).
"""

from __future__ import annotations

import re
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.domains.student.entities.student import Gender
from app.main import app
from app.models.curriculum import Curriculum
from app.models.level import Level
from app.models.program import Program
from app.models.school import School
from app.models.student import Student
from app.models.subject import Subject

SCHOOL_A = "tenant-a"
SCHOOL_B = "tenant-b"

ADMIN_CODES = (
    "students.view", "students.create", "students.update",
    "enrollments.view", "enrollments.create", "enrollments.update",
    "groups.view", "groups.create", "groups.update",
    "subjects.update",  # F/G: code/name change must never change the token
)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_identifiers.db"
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
    yield engine
    engine.dispose()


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


def _provision_chain(
    engine,
    tenant_id: str,
    suffix: str,
    *,
    subject_code: str = "Eng",
    subject_name: str = "English",
    token: str = "EN",
) -> None:
    """Tenant-scoped academic chain (English subject with its canonical
    token, 'L2' level) + student. The school is created only if absent so a
    single tenant can host several chains (e.g. FR/AR/unresolved fixtures)."""
    session = Session(engine)
    try:
        school = session.get(School, tenant_id)
        if school is None:
            school = School(
                id=tenant_id, name=f"School {tenant_id}", code=tenant_id,
            )
        student = Student(
            id=f"student-{suffix}", school_id=tenant_id,
            student_code=f"S-{suffix}", first_name="Test",
            last_name=f"Student {suffix}", gender=Gender.MALE,
            enrollment_date=date(2026, 1, 1),
        )
        subject = Subject(
            id=f"subject-{suffix}", school_id=tenant_id, tenant_id=tenant_id,
            code=subject_code, name=subject_name, token=token,
        )
        program = Program(
            id=f"program-{suffix}", school_id=tenant_id,
            code=f"PRG-{suffix}", name=f"Program {suffix}",
        )
        curriculum = Curriculum(
            id=f"curriculum-{suffix}", school_id=tenant_id,
            tenant_id=tenant_id, version=1, program_id=f"program-{suffix}",
            code="CUR", name="Curriculum",
        )
        level = Level(
            id=f"level-{suffix}", school_id=tenant_id,
            curriculum_id=f"curriculum-{suffix}",
            code="L2", name="Level 2",
        )
        session.add_all([school, student, subject, program, curriculum, level])
        session.commit()
    finally:
        session.close()


def _provision_user(engine, email, password, *, tenant_id, permission_codes):
    from datetime import datetime, timezone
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
        role_repo = SqlAlchemyRoleRepository(session)
        role = role_repo.get_by_name(f"role-{tenant_id}")
        if role is None:
            role = Role.create(name=f"role-{tenant_id}", audit_info=AuditInfo(created_at=now))
            for code in permission_codes:
                role.add_permission(PermissionCode(value=code))
            role_repo.add(role)
            session.flush()
        assignment_repo = SqlAlchemyRoleAssignmentRepository(session)
        assignment = RoleAssignment.create(
            user_id=user.id, role_id=role.id, tenant_id=tenant_id,
            audit_info=AuditInfo(created_at=now),
        )
        assignment_repo.add(assignment)
        session.flush()
        session.commit()
        return str(user.id)
    finally:
        session.close()


def _login(client, email, password):
    resp = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _switch(client, token, tenant_id):
    resp = client.post(
        "/api/v1/tenants/switch", json={"tenant_id": tenant_id},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_ctx(client, test_engine):
    _provision_user(
        test_engine, "admin@example.com", "password1",
        tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
    )
    _provision_chain(test_engine, SCHOOL_A, "1")
    _provision_chain(test_engine, SCHOOL_B, "2")
    token = _switch(client, _login(client, "admin@example.com", "password1"), SCHOOL_A)
    return client, token, test_engine


def _admin_b(client, test_engine):
    """Tenant-B administrator (per-tenant user — ID-008A practice)."""
    _provision_user(
        test_engine, "admin-b@example.com", "password1",
        tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
    )
    return _switch(
        client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B,
    )


class TestEnrollmentNumber:
    def test_generated_and_unique(self, admin_ctx):
        client, token, test_engine = admin_ctx
        payload = {
            "student_id": "student-1", "subject_id": "subject-1",
            "program_id": "program-1", "level_id": "level-1",
            "level_code": "L2", "level_name": "Level 2",
            "initial_status": "PENDING",
        }
        first = client.post("/enrollments", json=payload, headers=_auth(token))
        assert first.status_code == 201, first.text
        num1 = first.json()["enrollment_number"]
        assert re.fullmatch(r"ENR-\d{4}-\d{6}", num1) is not None
        # Duplicate open enrollment → 409 (open-enrollment invariant preserved)
        dup = client.post("/enrollments", json=payload, headers=_auth(token))
        assert dup.status_code == 409
        # Tenant B → independent sequence
        token_b = _admin_b(client, test_engine)
        third = client.post(
            "/enrollments",
            json={**payload, "student_id": "student-2", "subject_id": "subject-2",
                  "program_id": "program-2", "level_id": "level-2"},
            headers=_auth(token_b),
        )
        assert third.status_code == 201, third.text
        assert re.fullmatch(r"ENR-\d{4}-\d{6}", third.json()["enrollment_number"]) is not None
        assert third.json()["enrollment_number"].endswith("-000001")


class TestGroupCode:
    def _payload(self, subject_id, program_id, level_id, **overrides):
        payload = {
            "subject_id": subject_id, "program_id": program_id,
            "level_id": level_id, "name": "Group Test",
            "min_capacity": 1, "max_capacity": 10,
        }
        payload.update(overrides)
        return payload

    def _create(
        self, client, token, *,
        subject_id: str = "subject-1", program_id: str = "program-1",
        level_id: str = "level-1", **overrides,
    ):
        return client.post(
            "/groups",
            json=self._payload(subject_id, program_id, level_id, **overrides),
            headers=_auth(token),
        )

    def test_generated_code_and_sequence(self, admin_ctx):
        client, token, _ = admin_ctx
        first = self._create(client, token, segment="K")
        assert first.status_code == 201, first.text
        # English subject has code='Eng' but canonical token='EN' — the code
        # MUST use the canonical token, never the subject.code fallback.
        assert re.fullmatch(r"EN-K-L2-G\d{2}", first.json()["code"]) is not None
        assert first.json()["code"].endswith("G01")
        assert not first.json()["code"].startswith("ENG-")
        assert first.json()["segment"] == "K"
        second = self._create(client, token, segment="K", name="Group Two")
        assert second.status_code == 201
        assert second.json()["code"].endswith("G02")

    def test_french_and_arabic_canonical_tokens(self, admin_ctx):
        client, token, test_engine = admin_ctx
        # French subject (code 'Fre') with canonical token FR
        _provision_chain(test_engine, SCHOOL_A, "3",
                         subject_code="Fre", subject_name="French", token="FR")
        # Arabic subject (code 'Arb') with canonical token AR
        _provision_chain(test_engine, SCHOOL_A, "4",
                         subject_code="Arb", subject_name="Arabic", token="AR")

        fr = client.post(
            "/groups",
            json=self._payload("subject-3", "program-3", "level-3", segment="K"),
            headers=_auth(token),
        )
        assert fr.status_code == 201, fr.text
        assert re.fullmatch(r"FR-K-L2-G\d{2}", fr.json()["code"]) is not None
        assert fr.json()["code"].endswith("G01")

        ar = client.post(
            "/groups",
            json=self._payload("subject-4", "program-4", "level-4", segment="K"),
            headers=_auth(token),
        )
        assert ar.status_code == 201, ar.text
        assert re.fullmatch(r"AR-K-L2-G\d{2}", ar.json()["code"]) is not None
        assert ar.json()["code"].endswith("G01")

    def test_unresolved_subject_rejected(self, admin_ctx):
        client, token, test_engine = admin_ctx
        # Mathematics-like subject with NO canonical token (token=NULL)
        _provision_chain(test_engine, SCHOOL_A, "5",
                         subject_code="MATH", subject_name="Mathematics",
                         token=None)
        resp = self._create(
            client, token, subject_id="subject-5", program_id="program-5",
            level_id="level-5", segment="K",
        )
        assert resp.status_code == 400, resp.text
        assert "canonical token" in resp.json()["message"]
        # The unresolved subject must never leak a heuristic token.
        assert "MATH-K" not in resp.text
        assert "MA-K" not in resp.text

    def test_subject_code_change_keeps_canonical_token(self, admin_ctx):
        client, token, _ = admin_ctx
        # Changing subject.code must NOT change the canonical token.
        resp = client.put(
            "/subjects/subject-1", json={"code": "EG1"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        created = self._create(client, token, segment="K", name="After code change")
        assert created.status_code == 201, created.text
        assert created.json()["code"].startswith("EN-K-")
        assert not created.json()["code"].startswith("EG1-")

    def test_subject_name_change_keeps_canonical_token(self, admin_ctx):
        client, token, _ = admin_ctx
        # Changing subject.name must NOT change the canonical token.
        resp = client.put(
            "/subjects/subject-1", json={"name": "English Advanced"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        created = self._create(client, token, segment="K", name="After name change")
        assert created.status_code == 201, created.text
        assert created.json()["code"].startswith("EN-K-")

    def test_sequence_resets_per_segment(self, admin_ctx):
        client, token, _ = admin_ctx
        assert self._create(client, token, segment="K").json()["code"].endswith("G01")
        assert self._create(client, token, segment="T").json()["code"].endswith("G01")

    def test_tenant_isolation(self, admin_ctx):
        client, token, test_engine = admin_ctx
        assert self._create(client, token, segment="K").json()["code"].endswith("G01")
        token_b = _admin_b(client, test_engine)
        resp = client.post(
            "/groups",
            json={"subject_id": "subject-2", "program_id": "program-2",
                  "level_id": "level-2", "name": "Group B",
                  "segment": "K", "min_capacity": 1, "max_capacity": 10},
            headers=_auth(token_b),
        )
        assert resp.status_code == 201, resp.text
        assert resp.json()["code"].endswith("G01")  # independent sequence

    def test_invalid_segment_rejected(self, admin_ctx):
        client, token, _ = admin_ctx
        resp = self._create(client, token, segment="Z")
        assert resp.status_code == 400
        assert "Educational Segment" in resp.json()["message"]

    def test_manual_code_cannot_override_generation(self, admin_ctx):
        client, token, _ = admin_ctx
        resp = self._create(client, token, segment="K", code="HACK-CO")
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert re.fullmatch(r"EN-K-L2-G\d{2}", body["code"]) is not None
        assert body["legacy_source_code"] == "HACK-CO"

    def test_legacy_manual_path(self, admin_ctx):
        client, token, _ = admin_ctx
        resp = self._create(client, token, code="En-en2/2")
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["code"] == "En-en2/2"
        assert body["segment"] is None

    def test_operational_code_is_immutable(self, admin_ctx):
        client, token, _ = admin_ctx
        created = self._create(client, token, segment="K").json()
        resp = client.put(
            f"/groups/{created['id']}",
            json={"code": "OTHER-G01"},
            headers=_auth(token),
        )
        assert resp.status_code == 400
        assert "immutable" in resp.json()["message"]
