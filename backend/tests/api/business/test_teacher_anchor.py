"""TECH-004 (Phase 2): Teacher anchor behavior after legacy runtime retirement.

The teachers router no longer uses TeacherService/TeacherRepository. These
tests pin the invariants the retired layer preserved (contract preservation):

- POST /teachers/ provisions EXACTLY ONE Identity user (identity_users) +
  one legacy anchor user (users) + one teacher row (teachers) — no duplicate
  Identity provisioning.
- duplicate employee codes -> 409 with NO identity user created.
- R-02: DELETE /teachers/{id} removes the teacher row + its legacy anchor
  user; the Identity principal and its Teacher membership are intentionally
  untouched (Identity owns identity lifecycle; business deletes business rows).
- tenant isolation and update semantics remain intact.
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
    yield engine
    engine.dispose()
    if db_path.exists():
        db_path.unlink()


@pytest.fixture(scope="module")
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
    """A tenant-scoped admin able to create/read/update/delete teachers.

    Also seeds the "Teacher" role (with its ratified permission family) that
    POST /teachers/ assigns — mirroring the seed_identity_roles catalog.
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
                "attendance.record",
                "teaching.record_attendance",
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
            "teachers.delete",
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

        # EXACTLY ONE identity user, ONE legacy anchor user, ONE teacher.
        email = "teacher.one@example.com"
        assert _count_where(engine, "identity_users", f"email = '{email}'") == 1
        assert _count_where(engine, "users", f"email = '{email}'") == 1
        assert _count(engine, "teachers") == 1

        # The legacy anchor row is linked to the teacher row and carries the
        # non-verifiable sentinel (nothing authenticates against it).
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

    def test_delete_removes_anchor_and_keeps_identity_principal(
        self, client, engine, admin_token
    ):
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
        assert response.status_code == 200
        assert response.json() == {"message": "Teacher deleted successfully"}

        assert _count(engine, "teachers") == 0
        assert _count_where(engine, "users", "email = 'teacher.one@example.com'") == 0
        # R-02: the Identity principal survives business deletion...
        assert (
            _count_where(engine, "identity_users", "email = 'teacher.one@example.com'")
            == 1
        )
        assert (
            _count_where(
                engine,
                "identity_role_assignments",
                f"tenant_id = '{TENANT}'",
            )
            == 2
        )  # admin + teacher membership
        # ...and can still authenticate against Identity.
        token = _login(client, "teacher.one@example.com", "teacherpass1")
        assert _switch(client, token, TENANT)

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

        # Cross-tenant read is rejected at the anchor scope (ID-008A F4).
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
            session.add(
                Teacher(user_id=user.id, employee_code="T-999", specialization="Math")
            )
            session.commit()
            teacher_id = session.query(Teacher).filter_by(employee_code="T-999").first().id

        response = client.get(
            f"/teachers/{teacher_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 403
        assert response.json()["code"] == "FORBIDDEN"