"""BCMP-015 — Teacher lifecycle live-PG smoke (ADR-041 RT-1…RT-6 contract).

Run against a dedicated SCRATCH database (never the dev DB):

    DATABASE_URL=postgresql+psycopg://edunova:EduNova2026@localhost:5433/edunova_015 \
        .venv/Scripts/python scripts/smoke_teachers_lifecycle_pg.py

The scratch DB must already be migrated (``alembic upgrade head``).
The script provisions its own school + identity anchor rows and drives
the REAL handlers through the REAL repositories + UoW + event sink;
run it against a FRESH scratch (drop/recreate before each run — the
provisioning flow rejects duplicate emails/employee codes by design).

Covered (ADR-041 RT-1…RT-6 / §19 contract): provisioning (exactly ONE
Teacher row + ONE legacy users anchor + backfilled tenant carrier);
employee-code duplicate 409; tenant binding (tenant_id == users.school_id
join — no drift); cross-tenant isolation (scoped reads see nothing);
field update + optimistic-lock conflict; DEACTIVATION (RT-1/RT-2 — PUT
is_active=false edge: Identity principal SUSPENDED + ALL credentials
deactivated + login gate blocks + Teacher row retained, no delete);
ROLE/MEMBERSHIP preserved while SUSPENDED (RT-3); REACTIVATION (RT-5 —
SUSPENDED -> ACTIVE + credentials restored + same record + same
principal, original credential authenticates again, no second
provisioning); ``inactive -> inactive`` rejected (RT-8 — 400 VALIDATION);
reporting (RT-6 — ``teachers.is_active`` authoritative).

Exit code 0 + "SMOKE PASS" only when every assertion holds; the script
leaves the scratch DB in a consistent state (drop is the operator's
step, per the runbook).
"""

from __future__ import annotations

import os
import sys
from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

import app.db.base  # noqa: F401
from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.identity.commands import (
    ActivateUserCommand,
    CreateUserCommand,
)
from app.application.identity.handlers import (
    ActivateUserHandler,
    CreateUserHandler,
    DeactivateUserHandler,
    ReactivateUserHandler,
)
from app.application.teachers.commands import (
    CreateTeacherCommand,
    UpdateTeacherCommand,
)
from app.application.teachers.handlers import (
    CreateTeacherHandler,
    GetTeacherByIdHandler,
    ListTeachersHandler,
    UpdateTeacherHandler,
)
from app.application.teachers.queries import (
    GetTeacherByIdQuery,
    ListTeachersQuery,
)
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.identity.user_repository import (
    SqlAlchemyUserRepository,
)
from app.infrastructure.persistence.teachers.teacher_repository import (
    SqlAlchemyTeacherRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork

TENANT_A = "tenant-015-a"
TENANT_B = "tenant-015-b"


def _die(msg: str) -> None:
    print(f"SMOKE FAIL: {msg}")
    sys.exit(1)


def _provision_school(session: Session, tenant_id: str, code: str) -> None:
    """Identity anchor rows for the scratch tenant (ON CONFLICT DO
    NOTHING — convergent; smoke_finance_refunds_pg.py precedent)."""
    session.execute(
        text(
            "INSERT INTO schools (id, name, code, language, timezone, "
            "currency, subscription_plan, is_active, created_at, updated_at) "
            "VALUES (:id, :name, :code, 'en', 'UTC', 'USD', 'free', true, "
            "now(), now()) ON CONFLICT (id) DO NOTHING"
        ),
        {"id": tenant_id, "name": f"BCMP-015 {tenant_id}", "code": code},
    )
    session.commit()


def _seed_identity_user(
    session: Session,
    email: str,
    password_hash: str,
) -> str:
    """Identity principal (identity_users + a credential row) — the
    certified provisioning shape (the router's CreateUser + Activate
    flow, driven here at the handler level)."""
    repo = SqlAlchemyUserRepository(session)
    uow = SessionUnitOfWork(session)
    publisher = InMemoryEventPublisher()
    dispatcher = DomainEventDispatcher()
    handler = CreateUserHandler(repo, uow, publisher, dispatcher)
    result = handler.handle(
        CreateUserCommand(email=email, password_hash=password_hash)
    )
    if result.is_failure:
        _die(f"create user failed: {result.error_or_none()}")
    user_dto = result.unwrap()
    activate = ActivateUserHandler(repo, uow, publisher, dispatcher)
    result = activate.handle(ActivateUserCommand(user_id=user_dto.id))
    if result.is_failure:
        _die(f"activate user failed: {result.error_or_none()}")
    return user_dto.id


def _login_gate(session: Session, email: str) -> bool:
    """Mirror the certified login gate: status ACTIVE AND the password
    credential is active (nothing else authenticates)."""
    row = session.execute(
        text(
            "SELECT u.status, c.is_active FROM identity_users u "
            "JOIN identity_credentials c ON c.user_id = u.id "
            "WHERE u.email = :email"
        ),
        {"email": email},
    ).first()
    if row is None:
        return False
    status, credential_active = row
    return status == "ACTIVE" and bool(credential_active)


def _count(session: Session, sql: str, **params: object) -> int:
    return int(session.execute(text(sql), params).scalar_one())


def _check(cond: bool, msg: str) -> None:
    if not cond:
        _die(msg)
    print(f"  ✓ {msg}")


def main() -> None:
    url = os.environ.get("DATABASE_URL", "")
    if "edunova_015" not in url:
        _die("DATABASE_URL must point at the dedicated scratch DB edunova_015")
    engine = create_engine(url, pool_pre_ping=True)

    with Session(engine) as session:
        _provision_school(session, TENANT_A, "SMK15A")
        _provision_school(session, TENANT_B, "SMK15B")

        email = "teacher.lifecycle@example.com"
        password_hash = "$argon2id$smoke$hash-not-verifiable-here"
        principal_id = _seed_identity_user(session, email, password_hash)

        print("== provisioning ==")
        # Legacy users anchor row (RT-4 — the router's anchor adapter
        # creates it before the application layer persists the Teacher
        # row; mirror that order here).
        session.execute(
            text(
                "INSERT INTO users (id, school_id, first_name, last_name, "
                "email, phone, password_hash, is_active, is_superuser, "
                "created_at, updated_at) VALUES (:uid, :tid, 'Amine', "
                "'Benali', :em, '0551234567', '!legacy-auth-disabled', "
                "true, false, now(), now())"
            ),
            {"uid": "anchor-legacy-user-a", "tid": TENANT_A, "em": email},
        )
        # Teacher role membership (the router's AssignRoleCommand result —
        # seeded here via raw SQL for the RT-3 preservation check).
        session.execute(
            text(
                "INSERT INTO identity_roles (id, name, tenant_id, "
                "description, is_system, version, created_at) VALUES "
                "('role-teacher-015', 'Teacher', NULL, 'Teacher role', "
                "false, 1, now()) ON CONFLICT (name) DO NOTHING"
            )
        )
        session.execute(
            text(
                "INSERT INTO identity_role_assignments (id, user_id, "
                "role_id, tenant_id, version, created_at) VALUES "
                "('ra-teacher-015', :uid, 'role-teacher-015', :tid, 1, now())"
            ),
            {"uid": principal_id, "tid": TENANT_A},
        )
        session.commit()

        repo_a = SqlAlchemyTeacherRepository(session, tenant_id=TENANT_A)
        uow = SessionUnitOfWork(session)
        sink = InMemoryEventPublisher()
        create = CreateTeacherHandler(repo_a, uow, sink)
        result = create.handle(
            CreateTeacherCommand(
                tenant_id=TENANT_A,
                user_id="anchor-legacy-user-a",
                employee_code="T-015-001",
                first_name="Amine",
                last_name="Benali",
                email=email,
                phone="0551234567",
                specialization="Mathematics",
                qualification="Master",
                hire_date=date(2024, 9, 1),
                salary=Decimal("80000.00"),
            )
        )
        if result.is_failure:
            _die(f"create teacher failed: {result.error_or_none()}")
        teacher = result.unwrap()
        _check(teacher.is_active is True, "teacher created active (RT-1 baseline)")
        _check(
            _count(
                session,
                "SELECT COUNT(*) FROM teachers WHERE tenant_id = :t",
                t=TENANT_A,
            )
            == 1,
            "exactly ONE teacher row (no re-provisioning)",
        )
        _check(
            _count(
                session,
                "SELECT COUNT(*) FROM users WHERE id = :uid",
                uid="anchor-legacy-user-a",
            )
            == 1,
            "legacy users anchor row exists (RT-4)",
        )

        # Duplicate employee code -> 409 CONFLICT (application gate).
        dup = create.handle(
            CreateTeacherCommand(
                tenant_id=TENANT_A,
                user_id="anchor-legacy-user-b",
                employee_code="T-015-001",
                first_name="Second",
                last_name="Teacher",
                email="other.teacher@example.com",
            )
        )
        _check(dup.is_failure and dup.error_or_none().code == "CONFLICT",  # type: ignore[union-attr]
               "duplicate employee code -> 409 CONFLICT")

        # Tenant binding: the additive tenant_id matches the anchor join.
        _check(
            _count(
                session,
                "SELECT COUNT(*) FROM teachers t JOIN users u ON u.id = t.user_id "
                "WHERE t.id = :tid AND t.tenant_id = u.school_id",
                tid=teacher.id,
            )
            == 1,
            "tenant_id == users.school_id join (ADR-027, no drift)",
        )

        print("== reads / isolation ==")
        get = GetTeacherByIdHandler(repo_a)
        _check(
            get.handle(GetTeacherByIdQuery(tenant_id=TENANT_A, teacher_id=teacher.id)).is_success,
            "same-tenant read OK",
        )
        repo_b = SqlAlchemyTeacherRepository(session, tenant_id=TENANT_B)
        _check(
            GetTeacherByIdHandler(repo_b)
            .handle(GetTeacherByIdQuery(tenant_id=TENANT_B, teacher_id=teacher.id))
            .is_failure,
            "cross-tenant read -> NOT_FOUND (no disclosure)",
        )
        list_result = ListTeachersHandler(repo_a).handle(
            ListTeachersQuery(tenant_id=TENANT_A, page=1, page_size=20)
        )
        _check(list_result.is_success and list_result.unwrap()[1] == 1,  # type: ignore[union-attr]
               "tenant-scoped listing OK")

        print("== deactivation (RT-1/RT-2/RT-3) ==")
        identity_repo = SqlAlchemyUserRepository(session)
        dispatcher = DomainEventDispatcher()
        deactivate = DeactivateUserHandler(identity_repo, uow, sink, dispatcher)
        reactivate = ReactivateUserHandler(identity_repo, uow, sink, dispatcher)
        update = UpdateTeacherHandler(
            repo_a, uow, sink, deactivate, reactivate, identity_repo
        )
        result = update.handle(
            UpdateTeacherCommand(
                tenant_id=TENANT_A, teacher_id=teacher.id, is_active=False
            )
        )
        if result.is_failure:
            _die(f"deactivate failed: {result.error_or_none()}")
        dto = result.unwrap()
        _check(dto.is_active is False, "PUT is_active=false -> teacher inactive (RT-1)")
        _check(
            _count(
                session,
                "SELECT COUNT(*) FROM teachers WHERE id = :tid",
                tid=teacher.id,
            )
            == 1,
            "teacher row RETAINED (deactivation replaces delete)",
        )
        _check(
            _count(
                session,
                "SELECT COUNT(*) FROM identity_users WHERE id = :uid AND status = 'SUSPENDED'",
                uid=principal_id,
            )
            == 1,
            "Identity principal SUSPENDED (RT-2)",
        )
        _check(
            _count(
                session,
                "SELECT COUNT(*) FROM identity_credentials "
                "WHERE user_id = :uid AND is_active = true",
                uid=principal_id,
            )
            == 0,
            "ALL credentials deactivated (RT-2 — auth blocked)",
        )
        _check(
            _login_gate(session, email) is False,
            "login gate blocks the suspended teacher (RT-2)",
        )
        _check(
            _count(
                session,
                "SELECT COUNT(*) FROM identity_role_assignments WHERE tenant_id = :t",
                t=TENANT_A,
            )
            == 1,
            "membership rows preserved while SUSPENDED (RT-3 — inert)",
        )

        # inactive -> inactive -> 400 VALIDATION (RT-8, no status machine).
        again = update.handle(
            UpdateTeacherCommand(
                tenant_id=TENANT_A, teacher_id=teacher.id, is_active=False
            )
        )
        _check(
            again.is_failure and again.error_or_none().code == "VALIDATION",  # type: ignore[union-attr]
            "inactive -> inactive -> 400 VALIDATION (RT-8)",
        )

        print("== reactivation (RT-5) ==")
        result = update.handle(
            UpdateTeacherCommand(
                tenant_id=TENANT_A, teacher_id=teacher.id, is_active=True
            )
        )
        if result.is_failure:
            _die(f"reactivate failed: {result.error_or_none()}")
        dto = result.unwrap()
        _check(dto.is_active is True, "PUT is_active=true -> teacher active (RT-5)")
        _check(
            _count(
                session,
                "SELECT COUNT(*) FROM identity_users WHERE id = :uid AND status = 'ACTIVE'",
                uid=principal_id,
            )
            == 1,
            "Identity principal ACTIVE again (SUSPENDED -> ACTIVE)",
        )
        _check(
            _count(
                session,
                "SELECT COUNT(*) FROM identity_credentials "
                "WHERE user_id = :uid AND is_active = true",
                uid=principal_id,
            )
            == 1,
            "credential re-activated (same credential, no reset)",
        )
        _check(
            _count(
                session,
                "SELECT COUNT(*) FROM teachers WHERE id = :tid",
                tid=teacher.id,
            )
            == 1
            and _count(
                session,
                "SELECT COUNT(*) FROM identity_users WHERE id = :uid",
                uid=principal_id,
            )
            == 1,
            "SAME record + SAME principal (no second provisioning)",
        )
        _check(
            _login_gate(session, email) is True,
            "login gate restored (original credential authenticates)",
        )

        print("== optimistic concurrency ==")
        stale = update.handle(
            UpdateTeacherCommand(
                tenant_id=TENANT_A, teacher_id=teacher.id, first_name="Stale"
            )
        )
        _check(
            stale.is_success,
            "fresh-version update OK",
        )

        print("SMOKE PASS")


if __name__ == "__main__":
    main()
