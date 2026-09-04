"""ID-008 Phase 5 end-to-end: business endpoints sit behind the Identity chain.

Proves the full stack on one database (identity tables + legacy business
tables): Identity login -> tenant switch (ADR-027 membership) -> permission
evaluation -> business endpoint, plus the teacher provisioning flow where
Identity owns credentials and the legacy `users` row is only an FK anchor.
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

SCHOOL_A = "tenant-1"


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    """File-based SQLite engine with the full schema (identity + business)."""
    db_path = tmp_path_factory.mktemp("db") / "test_business.db"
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
    # BCMP-015 (ADR-041 §8): the legacy ORM ``teachers`` table is
    # created WITHOUT the additive modernization columns (frozen ORM
    # model); apply the migration shape exactly as the live migration
    # c2a3b4c5d6e7 does (tenant backfill from the anchor join,
    # version/is_active defaults, profile carriers).
    with engine.begin() as conn:
        conn.execute(
            text("ALTER TABLE teachers "
                 "ADD COLUMN tenant_id VARCHAR(36)")
        )
        conn.execute(
            text("ALTER TABLE teachers "
                 "ADD COLUMN version INTEGER DEFAULT 1")
        )
        conn.execute(
            text("ALTER TABLE teachers "
                 "ADD COLUMN is_active BOOLEAN DEFAULT 1")
        )
        conn.execute(
            text("ALTER TABLE teachers "
                 "ADD COLUMN first_name VARCHAR(100)")
        )
        conn.execute(
            text("ALTER TABLE teachers "
                 "ADD COLUMN last_name VARCHAR(100)")
        )
        conn.execute(
            text("ALTER TABLE teachers "
                 "ADD COLUMN email VARCHAR(255)")
        )
        conn.execute(
            text("ALTER TABLE teachers "
                 "ADD COLUMN phone VARCHAR(20)")
        )
        conn.execute(
            text("UPDATE teachers SET tenant_id = ("
                 "SELECT u.school_id FROM users u "
                 "WHERE u.id = teachers.user_id) "
                 "WHERE tenant_id IS NULL")
        )
        conn.execute(
            text("UPDATE teachers SET first_name = ("
                 "SELECT u.first_name FROM users u "
                 "WHERE u.id = teachers.user_id), "
                 "last_name = ("
                 "SELECT u.last_name FROM users u "
                 "WHERE u.id = teachers.user_id), "
                 "email = ("
                 "SELECT u.email FROM users u "
                 "WHERE u.id = teachers.user_id), "
                 "is_active = ("
                 "SELECT u.is_active FROM users u "
                 "WHERE u.id = teachers.user_id) "
                 "WHERE first_name IS NULL")
        )
        conn.execute(
            text("CREATE INDEX ix_teachers_tenant_id "
                 "ON teachers (tenant_id)")
        )
    # BCMP-010 (ADR-037 §8): the legacy ORM ``students`` table is
    # created WITHOUT the additive modernization columns (frozen ORM
    # model); apply the migration shape (R-5/R-2) exactly as the live
    # migration e4f8a1b2c9d6 does.
    with engine.begin() as conn:
        conn.execute(
            text("ALTER TABLE students ADD COLUMN tenant_id VARCHAR(36)")
        )
        conn.execute(
            text("ALTER TABLE students ADD COLUMN version INTEGER DEFAULT 1")
        )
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
    # BCMP-011 (ADR-038 §8): the legacy ORM ``academic_years`` table is
    # created WITHOUT the additive modernization columns (frozen ORM
    # model); apply the migration shape (R-5) exactly as the live
    # migration f6b1a2c3d4e5 does. The unique uq_school_academic_year
    # pre-exists in the legacy model (R-2).
    with engine.begin() as conn:
        conn.execute(
            text("ALTER TABLE academic_years "
                 "ADD COLUMN tenant_id VARCHAR(36)")
        )
        conn.execute(
            text("ALTER TABLE academic_years "
                 "ADD COLUMN version INTEGER DEFAULT 1")
        )
        conn.execute(
            text("UPDATE academic_years SET tenant_id = school_id "
                 "WHERE tenant_id IS NULL")
        )
        conn.execute(
            text("UPDATE academic_years SET version = 1 "
                 "WHERE version IS NULL")
        )
        conn.execute(
            text("CREATE INDEX ix_academic_years_tenant_id "
                 "ON academic_years (tenant_id)")
        )
    yield engine
    engine.dispose()
    if db_path.exists():
        db_path.unlink()


@pytest.fixture(autouse=True)
def _clean_tables(test_engine):
    """Truncate every table (identity + legacy) before each test."""
    with test_engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys=OFF"))
        for table in Base.metadata.sorted_tables:
            conn.execute(table.delete())
        conn.execute(text("PRAGMA foreign_keys=ON"))
        conn.commit()
    yield


@pytest.fixture
def client(test_engine):
    """Test client with only get_db overridden (same pattern as identity tests)."""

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
    role_name: str | None = None,
) -> str:
    """Create an ACTIVE Identity user, optionally with tenant membership."""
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
            role = role_repo.get_by_name(role_name or f"role-{tenant_id}")
            if role is None:
                role = Role.create(
                    name=role_name or f"role-{tenant_id}",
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


class TestBusinessAuthorization:
    def test_login_switch_then_business_request_allowed(self, client, test_engine):
        """A tenant member holding students.view reaches /students (200)."""
        _provision_user(
            test_engine,
            "teacher@example.com",
            "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("students.view",),
        )

        token = _login(client, "teacher@example.com", "password1")
        tenant_token = _switch(client, token, SCHOOL_A)

        response = client.get(
            "/students",
            headers={"Authorization": f"Bearer {tenant_token}"},
        )
        assert response.status_code == 200
        assert response.json() == []

    def test_business_request_forbidden_without_permission(self, client, test_engine):
        """Tenant member without students.view is rejected with 403."""
        _provision_user(
            test_engine,
            "viewer@example.com",
            "password1",
            tenant_id=SCHOOL_A,
            permission_codes=(),
        )

        token = _login(client, "viewer@example.com", "password1")
        tenant_token = _switch(client, token, SCHOOL_A)

        response = client.get(
            "/students",
            headers={"Authorization": f"Bearer {tenant_token}"},
        )
        assert response.status_code == 403
        assert response.json()["code"] == "FORBIDDEN"

    def test_business_request_requires_active_tenant(self, client, test_engine):
        """A token without tenant membership cannot reach business data."""
        _provision_user(
            test_engine,
            "nomember@example.com",
            "password1",
            permission_codes=("students.view",),
            tenant_id=None,
        )

        token = _login(client, "nomember@example.com", "password1")

        response = client.get(
            "/students",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403

    def test_teacher_provisioning_through_identity(self, client, test_engine):
        """POST /teachers provisions Identity user + Teacher role + membership,
        and the legacy row is only an FK anchor (login works via Identity)."""
        from app.models.school import School

        with Session(test_engine) as session:
            session.add(
                School(
                    id=SCHOOL_A,
                    name="School A",
                    code="SCHOOL-A",
                    email="school@example.com",
                )
            )
            session.commit()

        _provision_user(
            test_engine,
            "schooladmin@example.com",
            "adminpass1",
            tenant_id=SCHOOL_A,
            role_name="School Admin",
            permission_codes=("students.view", "teachers.create"),
        )
        _provision_user(
            test_engine,
            "teacherseed@example.com",
            "seedpass1",
            tenant_id=SCHOOL_A,
            role_name="Teacher",
            permission_codes=("students.view", "teaching.record_attendance"),
        )

        token = _login(client, "schooladmin@example.com", "adminpass1")
        tenant_token = _switch(client, token, SCHOOL_A)

        response = client.post(
            "/teachers/",
            json={
                "first_name": "Amine",
                "last_name": "Benali",
                "email": "amine.benali@example.com",
                "phone": "0551234567",
                "password": "teacherpass1",
                "employee_code": "T-001",
                "specialization": "Mathematics",
                "qualification": "Master",
                "hire_date": "2024-09-01",
                "salary": "80000",
            },
            headers={"Authorization": f"Bearer {tenant_token}"},
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["employee_code"] == "T-001"
        assert data["email"] == "amine.benali@example.com"
        assert data["is_active"] is True

        # The provisioned teacher authenticates against Identity and holds
        # tenant membership — the legacy row plays no part in auth.
        teacher_token = _login(client, "amine.benali@example.com", "teacherpass1")
        assert _switch(client, teacher_token, SCHOOL_A)

        # Duplicate provisioning is rejected by the Identity email gate.
        duplicate = client.post(
            "/teachers/",
            json={
                "first_name": "Amine",
                "last_name": "Benali",
                "email": "amine.benali@example.com",
                "phone": "0551234567",
                "password": "teacherpass1",
                "employee_code": "T-002",
            },
            headers={"Authorization": f"Bearer {tenant_token}"},
        )
        assert duplicate.status_code == 409
        assert duplicate.json()["code"] == "DUPLICATE_EMAIL"


# --- ID-008A F3: authorization coverage across every business router ---------


class TestBusinessAuthorizationCoverage:
    """Every business router must reject requests without the required
    permission (403) and allow them with it (200). ID-008A F3."""

    LIST_ENDPOINTS = [
        "/students",
        "/teachers/",
        "/academic-years/",
        "/programs/",
        "/classes/",
        "/levels/",
        "/groups/",
        "/enrollments/",
        "/sessions",
        "/curricula/",
        "/scopes/",
        "/templates/",
        "/reports/",
        "/operational-forms/",
        "/documents/",
        "/receipts/",
    ]

    @pytest.mark.parametrize("path", LIST_ENDPOINTS)
    def test_business_list_requires_permission(self, client, test_engine, path):
        """Authenticated tenant member WITHOUT permissions -> 403 on every router."""
        _provision_user(
            test_engine,
            "noperm@example.com",
            "password1",
            tenant_id=SCHOOL_A,
            permission_codes=(),
        )
        token = _login(client, "noperm@example.com", "password1")
        tenant_token = _switch(client, token, SCHOOL_A)

        response = client.get(path, headers={"Authorization": f"Bearer {tenant_token}"})
        assert response.status_code == 403, f"{path}: {response.text}"
        assert response.json()["code"] == "FORBIDDEN"

    @pytest.mark.parametrize("path", LIST_ENDPOINTS)
    def test_business_list_allowed_with_permission(self, client, test_engine, path):
        """Authenticated tenant member WITH the view permission -> 200 on every router."""
        _provision_user(
            test_engine,
            "withperm@example.com",
            "password1",
            tenant_id=SCHOOL_A,
            permission_codes=(
                "students.view",
                "teachers.view",
                "academic_years.view",
                "programs.view",
                "classes.view",
                "levels.view",
                "groups.view",
                "enrollments.view",
                "attendance.view",
                "curriculum.view",
                "scopes.view",
                "template.view",
                "report.view",
                "operational_form.view",
                "document.view",
                "receipt.view",
            ),
        )
        token = _login(client, "withperm@example.com", "password1")
        tenant_token = _switch(client, token, SCHOOL_A)

        response = client.get(path, headers={"Authorization": f"Bearer {tenant_token}"})
        assert response.status_code == 200, f"{path}: {response.text}"


# --- ID-008A F4: teacher tenant isolation ------------------------------------


class TestTeacherTenantIsolation:
    """Cross-tenant access to teacher data must be rejected with 403 and
    listings must be tenant-scoped. ID-008A F4."""

    SCHOOL_B = "tenant-2"

    def _seed_teacher(self, test_engine, school_id: str, employee_code: str) -> str:
        from app.models.school import School
        from app.models.teacher import Teacher
        from app.models.user import User

        with Session(test_engine) as session:
            session.add(
                School(
                    id=school_id,
                    name=f"School {school_id}",
                    code=f"SCHOOL-{school_id[-1]}",
                    email=f"{school_id}@example.com",
                )
            )
            user = User(
                school_id=school_id,
                first_name="First",
                last_name="Last",
                email=f"{employee_code.lower()}@example.com",
                password_hash="!legacy-auth-disabled",
                is_active=True,
            )
            session.add(user)
            session.flush()
            teacher = Teacher(
                user_id=user.id,
                employee_code=employee_code,
                specialization="Math",
                qualification="Master",
            )
            session.add(teacher)
            session.flush()
            # BCMP-015 additive columns (ADR-041 §8 — the frozen ORM
            # model does not know them; the sqlite schema carries the
            # migration shape applied by the test_engine fixture, so
            # the additive carrier is written via SQL).
            session.execute(
                text(
                    "UPDATE teachers SET tenant_id = :tid, "
                    "version = 1, is_active = 1, "
                    "first_name = 'First', last_name = 'Last', "
                    "email = :em WHERE id = :tid2"
                ),
                {"tid": school_id, "em": f"{employee_code.lower()}@example.com", "tid2": teacher.id},
            )
            session.commit()
            session.refresh(teacher)
            return teacher.id

    def _admin_token(self, client, test_engine, school_id: str) -> str:
        _provision_user(
            test_engine,
            f"admin{school_id}@example.com",
            "password1",
            tenant_id=school_id,
            permission_codes=(
                "teachers.view",
                "teachers.create",
                "teachers.update",
            ),
        )
        token = _login(client, f"admin{school_id}@example.com", "password1")
        return _switch(client, token, school_id)

    def test_list_is_tenant_scoped(self, client, test_engine):
        t1 = self._seed_teacher(test_engine, SCHOOL_A, "T-001")
        t2 = self._seed_teacher(test_engine, self.SCHOOL_B, "T-002")
        token = self._admin_token(client, test_engine, self.SCHOOL_B)

        response = client.get(
            "/teachers/", headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        items = response.json()["items"]
        ids = [t["id"] for t in items]
        assert t2 in ids
        assert t1 not in ids, "teacher from another tenant leaked into the listing"

    def test_get_cross_tenant_returns_403(self, client, test_engine):
        t1 = self._seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = self._admin_token(client, test_engine, self.SCHOOL_B)

        response = client.get(
            f"/teachers/{t1}", headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403
        assert response.json()["code"] == "FORBIDDEN"

    def test_get_own_tenant_returns_200(self, client, test_engine):
        t2 = self._seed_teacher(test_engine, self.SCHOOL_B, "T-002")
        token = self._admin_token(client, test_engine, self.SCHOOL_B)

        response = client.get(
            f"/teachers/{t2}", headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["employee_code"] == "T-002"

    def test_update_cross_tenant_returns_403(self, client, test_engine):
        t1 = self._seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = self._admin_token(client, test_engine, self.SCHOOL_B)

        response = client.put(
            f"/teachers/{t1}",
            json={"salary": "999999"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403

    def test_delete_is_not_routed_returns_405(self, client, test_engine):
        """BCMP-015 (ADR-041 RT-1): hard DELETE is retired — the verb is
        un-routed -> 405 Method Not Allowed for every caller (no
        ``teachers.delete`` permission exists)."""
        t1 = self._seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = self._admin_token(client, test_engine, self.SCHOOL_B)

        response = client.delete(
            f"/teachers/{t1}", headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 405

    def test_update_without_permission_returns_403(self, client, test_engine):
        t2 = self._seed_teacher(test_engine, self.SCHOOL_B, "T-002")
        _provision_user(
            test_engine,
            "viewonly@example.com",
            "password1",
            tenant_id=self.SCHOOL_B,
            permission_codes=("teachers.view",),
        )
        token = _login(client, "viewonly@example.com", "password1")
        tenant_token = _switch(client, token, self.SCHOOL_B)

        response = client.put(
            f"/teachers/{t2}",
            json={"salary": "999999"},
            headers={"Authorization": f"Bearer {tenant_token}"},
        )
        assert response.status_code == 403
