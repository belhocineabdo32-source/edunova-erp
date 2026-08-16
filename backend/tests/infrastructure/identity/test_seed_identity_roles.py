"""RBAC seed convergence tests (RELEASE HARDENING PHASE 2; BCMP-014;
BCMP-015).

Paper the canonical seed (`backend/scripts/seed_identity_roles.py`):

- run 1 provisions exactly the canonical matrix (3 roles / 92 rows);
- run 2 leaves the state byte-identical (idempotency);
- obsolete permissions injected into the dev DB (`students.delete`,
  `subjects.delete`, `teachers.delete` — absent from the canonical matrix
  for every role) are pruned on the next run (convergence);
- legitimate permissions are preserved;
- duplicate (role_id, permission_code) assignments are impossible (the
  composite primary key from migration b7e5c2a94d31 enforces it);
- roles NOT in the baseline (and their permissions) are never touched.

BCMP-014 (ADR-040 §14): ``finance.refund_view`` + ``finance.refund_create``
were added to super_admin and School Admin (Teacher unchanged) — the
canonical matrix moved from 90 to 92 assignments.

BCMP-015 (ADR-041 RT-1): ``teachers.delete`` REMOVED from super_admin
and School Admin (the DELETE verb is un-routed -> 405; deactivation
replaces delete) — the canonical matrix moved from 94 to 92 rows
(28/56/8). The obsolete ``teachers.delete`` code is now pruned by
the convergence mechanism (the legacy-preservation comment is retired
with the code).

L-2 (Board Decision OPTION A / PASS;
verification/BOARD_DECISION_L2_SUPER_ADMIN_PERMISSION_ENUMERATION.md):
the four existing pilot BC codes ``groups.view``, ``teaching.view``,
``attendance.view``, ``enrollments.view`` were added to the super_admin
canonical enumeration (enumeration-only correction; BR-AUTHZ-07 bypass
unchanged) — the canonical matrix moved from 92 to 96 rows (32/56/8).

SUPER_ADMIN — FULL EXISTING PERMISSION ENUMERATION (governed act):
super_admin now enumerates the complete operational matrix (the same
56-code list as School Admin, shared via OPERATIONAL_CANONICAL_CODES) —
the canonical matrix moved from 96 to 120 rows (56/56/8). Enumeration-only:
BR-AUTHZ-07 bypass and all authorization checks unchanged.

ATTENDANCE ACTOR & RBAC (approved Business Decision): attendance is recorded
by Reception/Admission staff — `attendance.record` and
`teaching.record_attendance` REMOVED from the Teacher canonical role
(Teacher keeps `attendance.view`) — the canonical matrix moved from
120 to 118 rows (56/56/6).
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domains.identity.value_objects.permission_code import PermissionCode
from app.infrastructure.persistence.identity.role_repository import (
    SqlAlchemyRoleRepository,
)
from app.infrastructure.persistence.identity.tables import (
    identity_role_permissions_table,
    identity_roles_table,
)
from scripts.seed_identity_roles import BASELINE_ROLES, main

TOTAL_CANONICAL = 184  # 89+89+6 (+5 ADR-045 T4 certificate codes per operational role)
CANONICAL_BY_ROLE = {"super_admin": 89, "School Admin": 89, "Teacher": 6}


def _permission_rows(session: Session) -> list[tuple[str, str]]:
    rows = session.execute(
        select(
            identity_role_permissions_table.c.role_id,
            identity_role_permissions_table.c.permission_code,
        ).order_by(
            identity_role_permissions_table.c.role_id,
            identity_role_permissions_table.c.permission_code,
        )
    ).all()
    return [(str(role_id), str(code)) for role_id, code in rows]


def _roles_by_name(session: Session) -> dict[str, str]:
    rows = session.execute(
        select(identity_roles_table.c.id, identity_roles_table.c.name)
    ).all()
    return {str(name): str(role_id) for role_id, name in rows}


def _permissions_of(session: Session, role_name: str) -> set[str]:
    roles = _roles_by_name(session)
    rows = (
        session.execute(
            select(identity_role_permissions_table.c.permission_code).where(
                identity_role_permissions_table.c.role_id == roles[role_name]
            )
        )
        .scalars()
        .all()
    )
    return {str(code) for code in rows}


def _inject(session: Session, role_name: str, code: str) -> None:
    """Simulate a legacy DB carrying an obsolete permission row."""
    repo = SqlAlchemyRoleRepository(session)
    role = repo.get_by_name(role_name)
    assert role is not None
    role.add_permission(PermissionCode(value=code))
    repo.update(role)
    session.commit()


class TestSeedIdentityRolesConvergence:
    def test_canonical_baseline_itself_is_184_assignments(self):
        total = sum(len(spec["permissions"]) for spec in BASELINE_ROLES)
        assert total == TOTAL_CANONICAL
        for spec in BASELINE_ROLES:
            assert len(spec["permissions"]) == CANONICAL_BY_ROLE[spec["name"]]
        # No duplicate code repeats within any single role spec (the
        # entity's add_permission would reject them).
        for spec in BASELINE_ROLES:
            codes = [str(code) for code in spec["permissions"]]
            assert len(set(codes)) == len(codes)

    def test_first_seed_creates_exactly_184_assignments(self, session):
        main(session)

        rows = _permission_rows(session)
        assert len(rows) == TOTAL_CANONICAL
        assert len(_roles_by_name(session)) == 3
        assert len(_permissions_of(session, "super_admin")) == 89
        assert len(_permissions_of(session, "School Admin")) == 89
        assert len(_permissions_of(session, "Teacher")) == 6

    def test_second_seed_run_is_identical(self, session):
        main(session)
        first = _permission_rows(session)

        main(session)
        second = _permission_rows(session)

        assert second == first
        assert len(second) == TOTAL_CANONICAL

    def test_seed_prunes_stale_students_delete(self, session):
        main(session)
        _inject(session, "super_admin", "students.delete")
        _inject(session, "School Admin", "students.delete")
        assert len(_permission_rows(session)) == TOTAL_CANONICAL + 2

        main(session)

        assert len(_permission_rows(session)) == TOTAL_CANONICAL
        assert "students.delete" not in _permissions_of(session, "super_admin")
        assert "students.delete" not in _permissions_of(session, "School Admin")

    def test_seed_prunes_stale_subjects_delete(self, session):
        main(session)
        _inject(session, "School Admin", "subjects.delete")
        assert len(_permission_rows(session)) == TOTAL_CANONICAL + 1

        main(session)

        assert len(_permission_rows(session)) == TOTAL_CANONICAL
        assert "subjects.delete" not in _permissions_of(session, "School Admin")

    def test_seed_prunes_stale_teachers_delete(self, session):
        main(session)
        _inject(session, "super_admin", "teachers.delete")
        _inject(session, "School Admin", "teachers.delete")
        assert len(_permission_rows(session)) == TOTAL_CANONICAL + 2

        main(session)

        assert len(_permission_rows(session)) == TOTAL_CANONICAL
        assert "teachers.delete" not in _permissions_of(session, "super_admin")
        assert "teachers.delete" not in _permissions_of(session, "School Admin")
        assert "teachers.delete" not in _permissions_of(session, "Teacher")

    def test_no_duplicate_assignments(self, session):
        main(session)
        main(session)

        total = session.execute(
            select(func.count()).select_from(identity_role_permissions_table)
        ).scalar_one()
        distinct = session.execute(
            select(func.count()).select_from(
                select(
                    identity_role_permissions_table.c.role_id,
                    identity_role_permissions_table.c.permission_code,
                )
                .distinct()
                .subquery()
            )
        ).scalar_one()
        assert total == distinct == TOTAL_CANONICAL

    def test_unrelated_role_permissions_remain_intact(self, session):
        main(session)
        repo = SqlAlchemyRoleRepository(session)
        registrar = repo.get_by_name("registrar")
        assert registrar is None
        from app.domains.identity.entities.role import Role
        from app.domains.shared.audit_info import AuditInfo
        from datetime import datetime, timezone

        registrar = Role.create(
            name="registrar",
            description="Admissions registrar",
            audit_info=AuditInfo(created_at=datetime.now(timezone.utc)),
        )
        registrar.add_permission(PermissionCode(value="admission.read"))
        repo.add(registrar)
        session.commit()

        main(session)

        registrar_again = repo.get_by_name("registrar")
        assert registrar_again is not None
        assert registrar_again.description == "Admissions registrar"
        assert [str(code) for code in registrar_again.permissions] == ["admission.read"]
        assert len(_permission_rows(session)) == TOTAL_CANONICAL + 1
