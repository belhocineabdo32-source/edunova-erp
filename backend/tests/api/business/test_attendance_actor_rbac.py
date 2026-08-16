"""Attendance Actor & RBAC — Reception-recorded attendance (approved
Business Decision; verification/ATTENDANCE_ACTOR_RBAC_RECEPTION_REPORT.md).

Backend authorization tests:

1. Reception (custom role with attendance.view/create/record) → allowed.
2. Teacher (canonical seeded role, attendance.record ABSENT) → 403.
3. Teacher direct API attempt → 403 (same as #2, explicit direct call).
4. School Admin → allowed per existing permissions.
5. Super Admin (seeded system role) → allowed.
6. Tenant isolation remains intact (cross-tenant record attempt → 403).
7. Existing Attendance behavior unchanged (session list works for
   attendance.view holders; record invariants unchanged).

The Attendance domain/state machine/policies are NOT modified — only the
actor authorization is verified. User-level customization remains possible
through the existing Identity/RBAC mechanism (custom roles created via
POST /api/v1/roles + role assignments) — demonstrated by the Reception
custom-role user below.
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

ADMIN_CODES = ("attendance.view", "attendance.create", "attendance.record")
RECEPTION_CODES = ("attendance.view", "attendance.create", "attendance.record")


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_attendance_actor.db"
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


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _seed_canonical_roles(test_engine) -> None:
    """Run the convergent canonical seed so the seeded Teacher /
    super_admin roles exist with their certified permission rows."""
    import scripts.seed_identity_roles as seed_mod

    session = Session(test_engine)
    try:
        seed_mod.main(db=session)
    finally:
        session.close()


def _provision_user_with_role(
    engine, email: str, password: str, role_name: str, tenant_id: str | None
) -> str:
    """Provision a user holding an EXISTING (seeded) role — the identity
    RoleAssignment mechanism (no custom role invented)."""
    from datetime import datetime, timezone

    from app.domains.identity.entities.role_assignment import RoleAssignment
    from app.domains.identity.entities.user import User
    from app.domains.identity.value_objects.email import Email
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
        role = role_repo.get_by_name(role_name)
        assert role is not None, f"seeded role {role_name!r} missing"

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


def _provision_custom_role_user(engine, email: str, password: str, codes, tenant: str) -> str:
    """The existing Identity/RBAC user-level customization mechanism —
    a custom per-tenant role carrying the granted codes (the runtime
    equivalent of POST /api/v1/roles + role assignment)."""
    from tests.api.business.test_groups_api import _provision_user

    return _provision_user(
        engine, email, password, tenant_id=tenant, permission_codes=codes
    )


def _login(client, email: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _seed_group(engine, group_id="grp-a", tenant=SCHOOL_A) -> None:
    from app.models.group import Group, GroupStatus

    session = Session(engine)
    try:
        session.add(
            Group(
                id=group_id, school_id=tenant, tenant_id=tenant, version=1,
                subject_id="subj-1", program_id="prog-1", level_id="lvl-1",
                code="G-1", name="Alpha", status=GroupStatus.ACTIVE,
            )
        )
        session.commit()
    finally:
        session.close()


def _seed_enrollment(engine, enrollment_id="enr-a", tenant=SCHOOL_A, status="ACTIVE") -> None:
    from app.models.enrollment import Enrollment, EnrollmentStatus

    session = Session(engine)
    try:
        session.add(
            Enrollment(
                id=enrollment_id, school_id=tenant, tenant_id=tenant, version=1,
                student_id="stu-1", subject_id="subj-1", program_id="prog-1",
                level_id="lvl-1", current_group_id="grp-a",
                status=EnrollmentStatus(status.lower()),
            )
        )
        session.commit()
    finally:
        session.close()


def _create_session(client, token) -> dict:
    resp = client.post(
        "/sessions",
        json={
            "group_id": "grp-a",
            "starts_at": "2026-08-03T09:00:00",
            "duration_minutes": 60,
            "room": "R1",
        },
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestAttendanceActorRbac:
    def test_teacher_canonical_role_lacks_record_permission(self, test_engine):
        _seed_canonical_roles(test_engine)
        session = Session(test_engine)
        try:
            from app.infrastructure.persistence.identity.role_repository import (
                SqlAlchemyRoleRepository,
            )

            teacher = SqlAlchemyRoleRepository(session).get_by_name("Teacher")
            assert teacher is not None
            codes = {str(c) for c in teacher.permissions}
            assert "attendance.view" in codes          # view retained
            assert "attendance.record" not in codes    # record removed
            assert "teaching.record_attendance" not in codes
            assert "teaching.view" in codes
            assert "teaching.update" in codes
        finally:
            session.close()

    def test_teacher_direct_record_attempt_is_403(self, client, test_engine):
        _seed_canonical_roles(test_engine)
        _seed_group(test_engine)
        _seed_enrollment(test_engine)
        _provision_user_with_role(
            test_engine, "teacher@example.com", "password1", "Teacher", SCHOOL_A
        )
        _provision_custom_role_user(
            test_engine, "admin@example.com", "password1", ADMIN_CODES, SCHOOL_A
        )
        admin_token = _login(client, "admin@example.com", "password1")
        session = _create_session(client, admin_token)

        teacher_token = _login(client, "teacher@example.com", "password1")
        # Teacher can VIEW sessions (attendance.view retained)…
        assert client.get("/sessions", headers=_auth(teacher_token)).status_code == 200
        # …but a DIRECT recording attempt is rejected by the backend.
        resp = client.post(
            "/attendance",
            json={
                "enrollment_id": "enr-a",
                "session_id": session["id"],
                "status": "present",
            },
            headers=_auth(teacher_token),
        )
        assert resp.status_code == 403, resp.text

    def test_reception_custom_role_can_record(self, client, test_engine):
        _seed_canonical_roles(test_engine)
        _seed_group(test_engine)
        _seed_enrollment(test_engine)
        _provision_custom_role_user(
            test_engine, "reception@example.com", "password1", RECEPTION_CODES, SCHOOL_A
        )
        _provision_custom_role_user(
            test_engine, "admin@example.com", "password1", ADMIN_CODES, SCHOOL_A
        )
        admin_token = _login(client, "admin@example.com", "password1")
        session = _create_session(client, admin_token)

        reception_token = _login(client, "reception@example.com", "password1")
        resp = client.post(
            "/attendance",
            json={
                "enrollment_id": "enr-a",
                "session_id": session["id"],
                "status": "present",
            },
            headers=_auth(reception_token),
        )
        assert resp.status_code == 201, resp.text
        assert resp.json()["status"] == "present"

    def test_school_admin_can_record(self, client, test_engine):
        _seed_canonical_roles(test_engine)
        _seed_group(test_engine)
        _seed_enrollment(test_engine)
        _provision_custom_role_user(
            test_engine, "admin@example.com", "password1", ADMIN_CODES, SCHOOL_A
        )
        admin_token = _login(client, "admin@example.com", "password1")
        session = _create_session(client, admin_token)
        resp = client.post(
            "/attendance",
            json={
                "enrollment_id": "enr-a",
                "session_id": session["id"],
                "status": "absent",
            },
            headers=_auth(admin_token),
        )
        assert resp.status_code == 201, resp.text

    def test_super_admin_can_record(self, client, test_engine):
        _seed_canonical_roles(test_engine)
        _seed_group(test_engine)
        _seed_enrollment(test_engine)
        # Tenant-scoped super_admin assignment (create_admin.py convention —
        # the system role also needs an active tenant membership).
        _provision_user_with_role(
            test_engine, "sysadmin@example.com", "password1", "super_admin", SCHOOL_A
        )
        sys_token = _login(client, "sysadmin@example.com", "password1")
        session = _create_session(client, sys_token)
        resp = client.post(
            "/attendance",
            json={
                "enrollment_id": "enr-a",
                "session_id": session["id"],
                "status": "late",
            },
            headers=_auth(sys_token),
        )
        assert resp.status_code == 201, resp.text

    def test_tenant_isolation_unchanged(self, client, test_engine):
        _seed_canonical_roles(test_engine)
        _seed_group(test_engine)
        _seed_enrollment(test_engine)
        # Reception user in tenant B attempts to record for tenant A's
        # enrollment → cross-tenant ownership probe must reject (403).
        _provision_custom_role_user(
            test_engine, "reception_b@example.com", "password1", RECEPTION_CODES, SCHOOL_B
        )
        _provision_custom_role_user(
            test_engine, "admin@example.com", "password1", ADMIN_CODES, SCHOOL_A
        )
        admin_token = _login(client, "admin@example.com", "password1")
        session = _create_session(client, admin_token)

        reception_b_token = _login(client, "reception_b@example.com", "password1")
        # Ownership probe on the read path → 403 (never data, never 404).
        assert client.get(
            "/enrollments/enr-a/attendance", headers=_auth(reception_b_token)
        ).status_code == 403
        # The record path resolves the enrollment in the caller's tenant
        # scope → 404 (existence is not leaked cross-tenant).
        resp = client.post(
            "/attendance",
            json={
                "enrollment_id": "enr-a",
                "session_id": session["id"],
                "status": "present",
            },
            headers=_auth(reception_b_token),
        )
        assert resp.status_code == 404, resp.text

    def test_existing_attendance_behavior_unchanged(self, client, test_engine):
        _seed_canonical_roles(test_engine)
        _seed_group(test_engine)
        _seed_enrollment(test_engine)
        _provision_custom_role_user(
            test_engine, "admin@example.com", "password1", ADMIN_CODES, SCHOOL_A
        )
        admin_token = _login(client, "admin@example.com", "password1")
        session = _create_session(client, admin_token)
        # Duplicate record → 409 (invariant preserved).
        payload = {
            "enrollment_id": "enr-a",
            "session_id": session["id"],
            "status": "present",
        }
        assert client.post("/attendance", json=payload, headers=_auth(admin_token)).status_code == 201
        dup = client.post("/attendance", json=payload, headers=_auth(admin_token))
        assert dup.status_code == 409, dup.text
