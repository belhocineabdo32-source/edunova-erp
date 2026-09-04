"""Teacher API contract (BCMP-015, ADR-041 RT-1…RT-6).

The teachers router is modernized onto the certified BC architecture
(application layer + tenant-scoped repository; the legacy
TeacherService/TeacherRepository runtime stays retired). These tests pin
the ratified contract:

- POST /teachers/ provisions EXACTLY ONE Identity user (identity_users)
  + one legacy anchor user (users) + one teacher row (teachers) — no
  duplicate Identity provisioning; the anchor carries the sentinel hash.
- duplicate employee codes -> 409 DUPLICATE_EMPLOYEE_CODE with NO
  identity user created.
- RT-1: DELETE /teachers/{id} is un-routed -> 405 (hard delete retired).
- RT-2: PUT is_active=false deactivates — Identity principal becomes
  SUSPENDED, ALL credentials deactivated, login BLOCKED immediately.
- RT-3: role/membership rows are preserved and inert while SUSPENDED.
- RT-5: PUT is_active=true reactivates SAME-RECORD — Identity principal
  ACTIVE, credentials restored, login works again, same principal +
  same teacher row (no second provisioning, no re-provisioning).
- RT-8: ``inactive -> inactive`` PUT -> 400 (no status machine).
- tenant isolation (cross-tenant GET/PUT -> 403) and update semantics
  remain intact.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from tests.api.business.test_business_authorization import (
    _login,
    _provision_user,
    _switch,
)

TENANT = "tenant-1"


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_teacher_anchor.db"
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
            text("ALTER TABLE teachers ADD COLUMN tenant_id VARCHAR(36)")
        )
        conn.execute(
            text("ALTER TABLE teachers ADD COLUMN version INTEGER DEFAULT 1")
        )
        conn.execute(
            text("ALTER TABLE teachers ADD COLUMN is_active BOOLEAN DEFAULT 1")
        )
        conn.execute(
            text("ALTER TABLE teachers ADD COLUMN first_name VARCHAR(100)")
        )
        conn.execute(
            text("ALTER TABLE teachers ADD COLUMN last_name VARCHAR(100)")
        )
        conn.execute(
            text("ALTER TABLE teachers ADD COLUMN email VARCHAR(255)")
        )
        conn.execute(
            text("ALTER TABLE teachers ADD COLUMN phone VARCHAR(20)")
        )
        conn.execute(
            text(
                "UPDATE teachers SET tenant_id = ("
                "SELECT u.school_id FROM users u "
                "WHERE u.id = teachers.user_id) "
                "WHERE tenant_id IS NULL"
            )
        )
        conn.execute(
            text(
                "UPDATE teachers SET first_name = ("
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
                "WHERE first_name IS NULL"
            )
        )
        conn.execute(
            text(
                "CREATE INDEX ix_teachers_tenant_id "
                "ON teachers (tenant_id)"
            )
        )
    yield engine
    engine.dispose()
    if db_path.exists():
        db_path.unlink()


@pytest.fixture
def school(engine):
    with Session(engine) as session:
        from app.models.school import School

        session.add(
            School(
                id=TENANT,
                name="School A",
                code="SCHOOL-A",
                email="school@example.com",
            )
        )
        session.commit()


@pytest.fixture
def client(engine):
    def override_get_db():
        session = Session(engine)
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def clean_tables(engine):
    with engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys=OFF"))
        for table in Base.metadata.sorted_tables:
            conn.execute(table.delete())
        conn.execute(text("PRAGMA foreign_keys=ON"))
        conn.commit()
    yield


@pytest.fixture
def admin_token(client, engine, school) -> str:
    """A tenant-scoped admin able to create/read/update teachers.

    Also seeds the "Teacher" role (with its ratified permission family)
    that POST /teachers/ assigns — mirroring the seed_identity_roles
    catalog. ``teachers.delete`` is intentionally ABSENT (BCMP-015 —
    RT-1: the code is retired from the seed); ``attendance.record`` and
    ``teaching.record_attendance`` are ABSENT per the Attendance Actor
    & RBAC decision (attendance is recorded by Reception/Admission
    staff; teachers view only).
    """
    now = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
    from app.domains.identity.entities.role import Role
    from app.domains.identity.value_objects.permission_code import PermissionCode
    from app.domains.shared.audit_info import AuditInfo
    from app.infrastructure.persistence.identity.role_repository import (
        SqlAlchemyRoleRepository,
    )

    with Session(engine) as session:
        role_repo = SqlAlchemyRoleRepository(session)
        if role_repo.get_by_name("Teacher") is None:
            role = Role.create(
                name="Teacher",
                is_system=False,
                audit_info=AuditInfo(created_at=now),
            )
            for code in (
                "students.view",
                "students.update",
                "teachers.view",
                "attendance.view",
                "teaching.view",
                "teaching.update",
            ):
                role.add_permission(PermissionCode(value=code))
            role_repo.add(role)
            session.commit()

    _provision_user(
        engine,
        "admin@example.com",
        "adminpass1",
        tenant_id=TENANT,
        role_name="School Admin",
        permission_codes=(
            "teachers.view",
            "teachers.create",
            "teachers.update",
            # OWNER DECISION D-3B: School Admin RETAINS compensation
            # visibility during the transition, so the salary field is
            # emitted in this fixture's responses (test_update_preserves_
            # contract_fields asserts salary == "95000.00").
            "teachers.compensation.view",
        ),
    )
    token = _login(client, "admin@example.com", "adminpass1")
    return _switch(client, token, TENANT)


def _payload(email: str = "teacher.one@example.com", code: str = "T-001") -> dict:
    return {
        "first_name": "First",
        "last_name": "Teacher",
        "email": email,
        "phone": "0551234567",
        "password": "teacherpass1",
        "employee_code": code,
        "specialization": "Mathematics",
        "qualification": "Master",
        "hire_date": "2024-09-01",
        "salary": "80000",
    }


def _count(engine, table: str) -> int:
    with engine.connect() as conn:
        return conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()


def _count_where(engine, table: str, where: str) -> int:
    with engine.connect() as conn:
        return conn.execute(text(f"SELECT COUNT(*) FROM {table} WHERE {where}")).scalar()


def _scalar(engine, sql: str):
    with engine.connect() as conn:
        return conn.execute(text(sql)).scalar()


class TestTeacherAnchorContract:
    def test_create_provisions_exactly_one_identity_user_and_anchor(
        self, client, engine, admin_token
    ):
        response = client.post(
            "/teachers/",
            json=_payload(),
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["employee_code"] == "T-001"
        assert data["email"] == "teacher.one@example.com"
        assert data["is_active"] is True
        assert data["first_name"] == "First"
        assert data["last_name"] == "Teacher"

        # EXACTLY ONE identity user, ONE legacy anchor user, ONE teacher.
        email = "teacher.one@example.com"
        assert _count_where(engine, "identity_users", f"email = '{email}'") == 1
        assert _count_where(engine, "users", f"email = '{email}'") == 1
        assert _count(engine, "teachers") == 1

        # The teacher row carries the additive tenant + profile carrier
        # (RT-4: Teacher BC owns the profile representation).
        assert _count_where(
            engine, "teachers", f"tenant_id = '{TENANT}' AND is_active = 1"
        ) == 1

        # The legacy anchor row is linked to the teacher row and carries
        # the non-verifiable sentinel (nothing authenticates against it).
        with engine.connect() as conn:
            anchor_id = conn.execute(
                text("SELECT user_id FROM teachers LIMIT 1")
            ).scalar()
            sentinel = conn.execute(
                text("SELECT password_hash FROM users WHERE id = :uid"),
                {"uid": anchor_id},
            ).scalar()
        assert sentinel == "!legacy-auth-disabled"

        # The teacher authenticates against Identity (anchor is not auth).
        teacher_token = _login(client, email, "teacherpass1")
        assert _switch(client, teacher_token, TENANT)

    def test_create_duplicate_employee_code_returns_409_and_no_identity_user(
        self, client, engine, admin_token
    ):
        first = client.post(
            "/teachers/",
            json=_payload(email="a@example.com", code="T-001"),
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert first.status_code == 200, first.text

        second = client.post(
            "/teachers/",
            json=_payload(email="b@example.com", code="T-001"),
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert second.status_code == 409
        assert second.json()["code"] == "DUPLICATE_EMPLOYEE_CODE"
        assert _count_where(engine, "identity_users", "email = 'b@example.com'") == 0

    def test_delete_is_not_routed_returns_405(self, client, engine, admin_token):
        """RT-1: hard DELETE is retired — the verb is un-routed -> 405
        for every caller (no ``teachers.delete`` permission exists)."""
        created = client.post(
            "/teachers/",
            json=_payload(),
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert created.status_code == 200, created.text
        teacher_id = created.json()["id"]

        response = client.delete(
            f"/teachers/{teacher_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 405

        # Nothing was deleted: teacher + anchor + principal all survive.
        assert _count(engine, "teachers") == 1
        assert _count_where(engine, "users", "email = 'teacher.one@example.com'") == 1
        assert (
            _count_where(engine, "identity_users", "email = 'teacher.one@example.com'")
            == 1
        )

    def test_update_preserves_contract_fields(self, client, engine, admin_token):
        created = client.post(
            "/teachers/",
            json=_payload(),
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        teacher_id = created.json()["id"]

        response = client.put(
            f"/teachers/{teacher_id}",
            json={"first_name": "Updated", "salary": "95000", "is_active": False},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["first_name"] == "Updated"
        assert data["salary"] == "95000.00"
        assert data["is_active"] is False
        assert data["employee_code"] == "T-001"

    def test_put_unknown_field_returns_422(self, client, engine, admin_token):
        """Boundary: unknown fields are rejected (extra="forbid" — the
        lifecycle edge is ``is_active`` ONLY, RT-8)."""
        created = client.post(
            "/teachers/",
            json=_payload(),
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        teacher_id = created.json()["id"]

        response = client.put(
            f"/teachers/{teacher_id}",
            json={"status": "FIRED"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 422

    def test_list_is_tenant_scoped_and_get_cross_tenant_403(
        self, client, engine, admin_token
    ):
        client.post(
            "/teachers/",
            json=_payload(code="T-002"),
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        listing = client.get(
            "/teachers/", headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert listing.status_code == 200
        assert listing.json()["total"] == 1

        # Cross-tenant read is rejected at the ownership probe
        # (ID-008A F4; the ORM-seeded row carries the additive tenant
        # carrier — written via SQL because the frozen ORM model does
        # not know the modernization columns — so the probe sees a
        # foreign record -> 403).
        with Session(engine) as session:
            from app.models.school import School

            session.add(
                School(id="tenant-2", name="School B", code="SCHOOL-B", email="sb@example.com")
            )
            from app.models.teacher import Teacher
            from app.models.user import User

            user = User(
                school_id="tenant-2",
                first_name="Other",
                last_name="Tenant",
                email="other.tenant@example.com",
                password_hash="!legacy-auth-disabled",
                is_active=True,
            )
            session.add(user)
            session.flush()
            teacher = Teacher(
                user_id=user.id,
                employee_code="T-999",
                specialization="Math",
            )
            session.add(teacher)
            session.flush()
            session.execute(
                text(
                    "UPDATE teachers SET tenant_id = 'tenant-2', "
                    "version = 1, is_active = 1, "
                    "first_name = 'Other', last_name = 'Tenant', "
                    "email = 'other.tenant@example.com' "
                    "WHERE id = :tid"
                ),
                {"tid": teacher.id},
            )
            session.commit()
            teacher_id = teacher.id

        response = client.get(
            f"/teachers/{teacher_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 403
        assert response.json()["code"] == "FORBIDDEN"


class TestTeacherLifecycleIdentityCoordination:
    """RT-1…RT-6 end-to-end: PUT is_active drives the Identity
    principal through the existing deactivation/reactivation machinery."""

    def _create(self, client, admin_token, email="lifecycle@example.com"):
        response = client.post(
            "/teachers/",
            json=_payload(email=email, code="T-LC"),
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200, response.text
        return response.json()

    def test_deactivation_suspends_identity_and_blocks_login(
        self, client, engine, admin_token
    ):
        created = self._create(client, admin_token)
        teacher_id = created["id"]
        email = "lifecycle@example.com"

        # Pre-state: principal ACTIVE, credential active, login works.
        assert _scalar(
            engine,
            f"SELECT status FROM identity_users WHERE email = '{email}'",
        ) == "ACTIVE"
        assert (
            _scalar(
                engine,
                f"SELECT is_active FROM identity_credentials WHERE user_id = "
                f"(SELECT id FROM identity_users WHERE email = '{email}')",
            )
            == 1
        )
        teacher_token = _login(client, email, "teacherpass1")
        assert _switch(client, teacher_token, TENANT)

        # RT-1: PUT is_active=false — soft-terminal deactivation.
        response = client.put(
            f"/teachers/{teacher_id}",
            json={"is_active": False},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200, response.text
        assert response.json()["is_active"] is False

        # RT-2: Identity principal SUSPENDED, ALL credentials deactivated.
        assert _scalar(
            engine,
            f"SELECT status FROM identity_users WHERE email = '{email}'",
        ) == "SUSPENDED"
        assert (
            _scalar(
                engine,
                f"SELECT COUNT(*) FROM identity_credentials WHERE user_id = "
                f"(SELECT id FROM identity_users WHERE email = '{email}') "
                f"AND is_active = 1",
            )
            == 0
        )
        # Auth is blocked immediately (login gate: status ACTIVE AND
        # credential active).
        blocked = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "teacherpass1"},
        )
        assert blocked.status_code == 401

        # RT-3: role/membership preserved and inert while SUSPENDED.
        assert (
            _count_where(
                engine,
                "identity_role_assignments",
                f"tenant_id = '{TENANT}'",
            )
            == 2
        )  # admin + teacher membership — preserved, not revoked

        # The teacher row survives (deactivation replaces delete).
        assert _count(engine, "teachers") == 1

    def test_reactivation_restores_same_record_and_login(
        self, client, engine, admin_token
    ):
        created = self._create(client, admin_token)
        teacher_id = created["id"]
        email = "lifecycle@example.com"
        principal_id = _scalar(
            engine, f"SELECT id FROM identity_users WHERE email = '{email}'"
        )

        client.put(
            f"/teachers/{teacher_id}",
            json={"is_active": False},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert _scalar(
            engine,
            f"SELECT status FROM identity_users WHERE email = '{email}'",
        ) == "SUSPENDED"

        # RT-5: PUT is_active=true — SAME-RECORD reactivation.
        response = client.put(
            f"/teachers/{teacher_id}",
            json={"is_active": True},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200, response.text
        assert response.json()["is_active"] is True

        # Identity principal ACTIVE + credential re-activated.
        assert _scalar(
            engine,
            f"SELECT status FROM identity_users WHERE email = '{email}'",
        ) == "ACTIVE"
        assert (
            _scalar(
                engine,
                f"SELECT is_active FROM identity_credentials WHERE user_id = "
                f"(SELECT id FROM identity_users WHERE email = '{email}')",
            )
            == 1
        )
        # Same principal (no re-provisioning)…
        assert (
            _scalar(engine, f"SELECT id FROM identity_users WHERE email = '{email}'")
            == principal_id
        )
        # …same teacher row (no second record)…
        assert _count(engine, "teachers") == 1
        assert _count_where(engine, "teachers", f"id = '{teacher_id}'") == 1
        # …same anchor row…
        assert _count_where(engine, "users", f"email = '{email}'") == 1
        # …and the ORIGINAL password still authenticates (no forced
        # password reset, no re-provisioning).
        teacher_token = _login(client, email, "teacherpass1")
        assert _switch(client, teacher_token, TENANT)

    def test_inactive_to_inactive_put_returns_400(self, client, engine, admin_token):
        created = self._create(client, admin_token)
        teacher_id = created["id"]

        client.put(
            f"/teachers/{teacher_id}",
            json={"is_active": False},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        # RT-8: re-affirming a soft-terminal state is a 400 (no status
        # machine), not a no-op.
        response = client.put(
            f"/teachers/{teacher_id}",
            json={"is_active": False},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 400
        assert "already inactive" in response.text

    def test_active_to_active_put_is_noop(self, client, engine, admin_token):
        created = self._create(client, admin_token)
        teacher_id = created["id"]

        response = client.put(
            f"/teachers/{teacher_id}",
            json={"is_active": True, "first_name": "Still"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["is_active"] is True
        assert data["first_name"] == "Still"
        # Identity principal stays ACTIVE (no churn on no-op edges).
        assert (
            _scalar(
                engine,
                "SELECT status FROM identity_users "
                "WHERE email = 'lifecycle@example.com'",
            )
            == "ACTIVE"
        )
