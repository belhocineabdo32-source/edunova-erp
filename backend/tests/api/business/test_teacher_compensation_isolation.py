"""OWNER DECISION D-3B — teacher compensation (salary) isolation.

The GAP RESOLUTION RULING narrowed immediate scope to a single code change:
protect the ``salary`` field behind a canonical permission,
``teachers.compensation.view``. Holding ``teachers.view`` MUST NOT expose
compensation. The backend is the security boundary (the frontend gate is a
second, non-authoritative layer proven in ``TeacherDetail`` frontend tests).

These tests cover the owner's 10 acceptance criteria, proven end-to-end on
one database (Identity login -> tenant switch -> permission evaluation ->
business endpoint), reusing the certified ``test_business_authorization``
harness shape (self-contained per file — there is no shared business
conftest). Criterion numbering follows the owner's re-issued D-3B mandate:

  1.  School Admin can view salary during transition   (holds the code)
  2.  Teacher cannot view salary                       (no code)
  3.  Receptionist cannot view salary                  (no code)
  4.  ``teachers.view`` alone does not expose salary
  5.  ``teachers.compensation.view`` allows salary     (also the future
      Director / Manager / Financial Officer path)
  6.  Backend response omits salary when unauthorized
  7.  Frontend hides salary without the permission     (frontend test file)
  8.  Tenant isolation remains intact under the compensation gate
  9.  NO role-name authorization branch exists (the gate reads a permission
      code, never a role name)
  10. Existing teacher API behaviour remains intact    (full backend
      regression suite, not this file)

Authorization is claims-only (ADR-027 §10): a role is merely a bag of
permission codes at provisioning time. To prove criterion 9 the tests bind
roles and codes ADVERSARIALLY — a role NAMED "Receptionist" that happens to
carry the code CAN read salary, and a role NAMED "Director" that lacks it
CANNOT. Only the code decides.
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
SCHOOL_B = "tenant-2"

# The canonical compensation-read permission (matches
# ``app.api.v1.teachers.COMPENSATION_VIEW_CODE`` and the seed matrix).
COMPENSATION = "teachers.compensation.view"

# A known, quantized salary figure seeded on the teacher row. The response
# boundary re-quantizes to 2 decimals (Numeric(10,2) parity), so the
# authorized body must carry exactly this string.
SEEDED_SALARY = "80000.00"


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    """File-based SQLite engine with the full schema (identity + business)."""
    db_path = tmp_path_factory.mktemp("db") / "test_compensation.db"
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
    # BCMP-015 (ADR-041 §8): the legacy ORM ``teachers`` table is created
    # WITHOUT the additive modernization columns (frozen ORM model); apply
    # the migration shape exactly as the live migration c2a3b4c5d6e7 does.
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
            text("CREATE INDEX ix_teachers_tenant_id ON teachers (tenant_id)")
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
    """Create an ACTIVE Identity user, optionally with tenant membership.

    Verbatim shape from ``test_business_authorization._provision_user`` — a
    role is created (if absent) as a bag of the given permission codes and
    assigned to the user within ``tenant_id``.
    """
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


def _seed_teacher(
    engine,
    school_id: str,
    employee_code: str,
    *,
    salary: str = SEEDED_SALARY,
) -> str:
    """Seed a School + legacy anchor + Teacher row carrying a known salary.

    Mirrors ``TestTeacherTenantIsolation._seed_teacher`` and additionally
    writes the salary (Numeric(10,2)) so the compensation gate has a real
    figure to disclose or withhold.
    """
    from app.models.school import School
    from app.models.teacher import Teacher
    from app.models.user import User

    with Session(engine) as session:
        if session.get(School, school_id) is None:
            session.add(
                School(
                    id=school_id,
                    name=f"School {school_id}",
                    code=f"SCHOOL-{school_id[-1]}",
                    email=f"{school_id}@example.com",
                )
            )
            session.flush()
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
            salary=salary,
        )
        session.add(teacher)
        session.flush()
        # BCMP-015 additive columns (ADR-041 §8): the frozen ORM model does
        # not know tenant_id/version/is_active/profile carriers; write them
        # via SQL against the migration-shaped sqlite schema.
        session.execute(
            text(
                "UPDATE teachers SET tenant_id = :tid, version = 1, "
                "is_active = 1, first_name = 'First', last_name = 'Last', "
                "email = :em WHERE id = :pk"
            ),
            {
                "tid": school_id,
                "em": f"{employee_code.lower()}@example.com",
                "pk": teacher.id,
            },
        )
        session.commit()
        session.refresh(teacher)
        return teacher.id


def _token(
    client,
    engine,
    email: str,
    *,
    tenant_id: str,
    permission_codes: tuple[str, ...],
    role_name: str,
) -> str:
    """Provision -> login -> switch, returning a tenant-scoped token."""
    _provision_user(
        engine,
        email,
        "password1",
        tenant_id=tenant_id,
        permission_codes=permission_codes,
        role_name=role_name,
    )
    token = _login(client, email, "password1")
    return _switch(client, token, tenant_id)


def _get_teacher(client, token: str, teacher_id: str):
    return client.get(
        f"/teachers/{teacher_id}",
        headers={"Authorization": f"Bearer {token}"},
    )


# --- Criteria 1 & 5: roles that HOLD the code can read salary -----------------


class TestAuthorizedRolesReadSalary:
    """Director, Manager/Financial Officer and (transition) School Admin all
    carry ``teachers.compensation.view`` and therefore see the salary figure.

    The role NAME is incidental — each is provisioned as a bag of codes that
    INCLUDES the compensation code alongside ``teachers.view``.
    """

    @pytest.mark.parametrize(
        "role_name",
        ["Director", "Manager", "Financial Officer", "School Admin"],
    )
    def test_role_holding_compensation_view_reads_salary(
        self, client, test_engine, role_name
    ):
        teacher_id = _seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = _token(
            client,
            test_engine,
            f"{role_name.replace(' ', '').lower()}@example.com",
            tenant_id=SCHOOL_A,
            permission_codes=("teachers.view", COMPENSATION),
            role_name=role_name,
        )

        resp = _get_teacher(client, token, teacher_id)
        assert resp.status_code == 200, resp.text
        assert resp.json()["salary"] == SEEDED_SALARY, (
            f"{role_name} holds {COMPENSATION} and must see the salary figure"
        )

    def test_director_can_read_salary(self, client, test_engine):
        """Criterion 5 — the code allows salary; future Director path."""
        teacher_id = _seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = _token(
            client,
            test_engine,
            "director@example.com",
            tenant_id=SCHOOL_A,
            permission_codes=("teachers.view", COMPENSATION),
            role_name="Director",
        )
        assert _get_teacher(client, token, teacher_id).json()["salary"] == (
            SEEDED_SALARY
        )

    def test_manager_financial_officer_can_read_salary(self, client, test_engine):
        """Criterion 5 — future Manager / Financial Officer path."""
        teacher_id = _seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = _token(
            client,
            test_engine,
            "financialofficer@example.com",
            tenant_id=SCHOOL_A,
            permission_codes=("teachers.view", COMPENSATION),
            role_name="Financial Officer",
        )
        assert _get_teacher(client, token, teacher_id).json()["salary"] == (
            SEEDED_SALARY
        )

    def test_school_admin_reads_salary_during_transition(self, client, test_engine):
        """Criterion 1 — existing School Admin RETAINS compensation
        visibility during the transition (D-3B: do not remove it before a
        safe School Admin -> Director migration path exists)."""
        teacher_id = _seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = _token(
            client,
            test_engine,
            "schooladmin@example.com",
            tenant_id=SCHOOL_A,
            permission_codes=("teachers.view", COMPENSATION),
            role_name="School Admin",
        )
        assert _get_teacher(client, token, teacher_id).json()["salary"] == (
            SEEDED_SALARY
        )


# --- Criteria 2-4: roles WITHOUT the code cannot read salary -----------------


class TestUnauthorizedRolesCannotReadSalary:
    """Receptionist, Teacher, and any ``teachers.view``-only caller are
    denied the compensation figure (the field is redacted to null)."""

    def test_receptionist_cannot_read_salary(self, client, test_engine):
        """Criterion 3 — Receptionist has no compensation code."""
        teacher_id = _seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = _token(
            client,
            test_engine,
            "receptionist@example.com",
            tenant_id=SCHOOL_A,
            permission_codes=("teachers.view",),
            role_name="Receptionist",
        )
        resp = _get_teacher(client, token, teacher_id)
        assert resp.status_code == 200, resp.text
        assert resp.json()["salary"] is None

    def test_teacher_cannot_read_salary(self, client, test_engine):
        """Criterion 2 — Teacher's canonical 6-code spec omits compensation."""
        teacher_id = _seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = _token(
            client,
            test_engine,
            "teacher@example.com",
            tenant_id=SCHOOL_A,
            permission_codes=(
                "students.view",
                "students.update",
                "teachers.view",
                "attendance.view",
                "teaching.view",
                "teaching.update",
            ),
            role_name="Teacher",
        )
        resp = _get_teacher(client, token, teacher_id)
        assert resp.status_code == 200, resp.text
        assert resp.json()["salary"] is None

    def test_teachers_view_alone_does_not_expose_salary(self, client, test_engine):
        """Criterion 4 — ``teachers.view`` is NOT sufficient for compensation.

        This is the exact leak the owner mandated closing: "TeacherResponse
        .salary must not be exposed merely because the caller has
        teachers.view"."""
        teacher_id = _seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = _token(
            client,
            test_engine,
            "viewonly@example.com",
            tenant_id=SCHOOL_A,
            permission_codes=("teachers.view",),
            role_name="ViewOnly",
        )
        resp = _get_teacher(client, token, teacher_id)
        assert resp.status_code == 200, resp.text
        assert resp.json()["salary"] is None


# --- Criterion 6: the serialized body carries no salary figure ---------------


class TestBackendResponseWithholdsSalary:
    """The backend is the security boundary: when unauthorized, the salary
    FIGURE must not appear anywhere in the serialized response — neither in
    the ``salary`` key (null) nor as a stray substring."""

    def test_unauthorized_get_body_has_no_salary_figure(self, client, test_engine):
        """Criterion 6 — GET detail."""
        teacher_id = _seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = _token(
            client,
            test_engine,
            "viewonly@example.com",
            tenant_id=SCHOOL_A,
            permission_codes=("teachers.view",),
            role_name="ViewOnly",
        )
        resp = _get_teacher(client, token, teacher_id)
        assert resp.status_code == 200, resp.text
        assert resp.json()["salary"] is None
        # Interpretation-independent: the numeric figure never reaches the
        # wire, whether one reads "does not contain" as null or key-absence.
        assert "80000" not in resp.text

    def test_unauthorized_list_body_has_no_salary_figure(self, client, test_engine):
        """Criterion 6 — list endpoint (per-item redaction)."""
        _seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = _token(
            client,
            test_engine,
            "viewonly@example.com",
            tenant_id=SCHOOL_A,
            permission_codes=("teachers.view",),
            role_name="ViewOnly",
        )
        resp = client.get(
            "/teachers/", headers={"Authorization": f"Bearer {token}"}
        )
        assert resp.status_code == 200, resp.text
        items = resp.json()["items"]
        assert items and all(item["salary"] is None for item in items)
        assert "80000" not in resp.text

    def test_authorized_body_does_carry_the_salary_figure(self, client, test_engine):
        """Control for criterion 6 — an authorized caller DOES receive it, so
        the redaction is caller-scoped, not a blanket removal."""
        teacher_id = _seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = _token(
            client,
            test_engine,
            "director@example.com",
            tenant_id=SCHOOL_A,
            permission_codes=("teachers.view", COMPENSATION),
            role_name="Director",
        )
        resp = _get_teacher(client, token, teacher_id)
        assert resp.status_code == 200, resp.text
        assert resp.json()["salary"] == SEEDED_SALARY
        assert "80000.00" in resp.text


# --- Criterion 8: tenant isolation is unaffected by the compensation gate -----


class TestTenantIsolationIntactUnderGate:
    """The compensation gate composes with tenant isolation (ID-008A F4):
    it never widens cross-tenant access, and a compensation-holder in one
    tenant still cannot reach another tenant's teacher."""

    def test_cross_tenant_get_is_403_even_for_compensation_holder(
        self, client, test_engine
    ):
        """Criterion 8 — a Director in SCHOOL_B holding compensation is still
        403 against a SCHOOL_A teacher (isolation precedes disclosure)."""
        t_a = _seed_teacher(test_engine, SCHOOL_A, "T-001")
        _seed_teacher(test_engine, SCHOOL_B, "T-002")
        token = _token(
            client,
            test_engine,
            "directorb@example.com",
            tenant_id=SCHOOL_B,
            permission_codes=("teachers.view", COMPENSATION),
            role_name="Director",
        )
        resp = _get_teacher(client, token, t_a)
        assert resp.status_code == 403
        assert resp.json()["code"] == "FORBIDDEN"

    def test_own_tenant_disclosure_still_scoped(self, client, test_engine):
        """Criterion 8 — within its own tenant the holder sees the salary; the
        listing never leaks the other tenant's row."""
        _seed_teacher(test_engine, SCHOOL_A, "T-001")
        t_b = _seed_teacher(test_engine, SCHOOL_B, "T-002")
        token = _token(
            client,
            test_engine,
            "directorb@example.com",
            tenant_id=SCHOOL_B,
            permission_codes=("teachers.view", COMPENSATION),
            role_name="Director",
        )
        resp = client.get(
            "/teachers/", headers={"Authorization": f"Bearer {token}"}
        )
        assert resp.status_code == 200, resp.text
        items = resp.json()["items"]
        ids = [t["id"] for t in items]
        assert t_b in ids
        assert len(ids) == 1, "compensation gate must not widen tenant scope"
        assert items[0]["salary"] == SEEDED_SALARY


# --- Criterion 9: the gate reads a PERMISSION, never a ROLE NAME --------------


class TestNoRoleNameBranch:
    """The authorization boundary must not branch on role name. Proven
    adversarially: identical role NAMES yield OPPOSITE disclosure purely on
    whether the permission CODE is present."""

    def test_role_named_receptionist_but_holding_code_reads_salary(
        self, client, test_engine
    ):
        """A role literally named "Receptionist" that carries the code CAN
        read salary — impossible if a role-name deny-branch existed."""
        teacher_id = _seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = _token(
            client,
            test_engine,
            "recep-with-code@example.com",
            tenant_id=SCHOOL_A,
            permission_codes=("teachers.view", COMPENSATION),
            role_name="Receptionist",
        )
        resp = _get_teacher(client, token, teacher_id)
        assert resp.status_code == 200, resp.text
        assert resp.json()["salary"] == SEEDED_SALARY

    def test_role_named_director_but_lacking_code_cannot_read_salary(
        self, client, test_engine
    ):
        """A role literally named "Director" that LACKS the code CANNOT read
        salary — impossible if a role-name allow-branch existed."""
        teacher_id = _seed_teacher(test_engine, SCHOOL_A, "T-001")
        token = _token(
            client,
            test_engine,
            "director-no-code@example.com",
            tenant_id=SCHOOL_A,
            permission_codes=("teachers.view",),
            role_name="Director",
        )
        resp = _get_teacher(client, token, teacher_id)
        assert resp.status_code == 200, resp.text
        assert resp.json()["salary"] is None
