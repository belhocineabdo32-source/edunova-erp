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

ADR-044 Phase 2 (Books Configuration — Implementation Authorization Act,
Q-B8 RESOLVED): `books.view` + `books.manage` added to super_admin and
School Admin only (Teacher unchanged) — the canonical matrix moved from
184 to 188 rows (91/91/6).

ADR-033 §19.7 / ACT-21: ``admission.decide`` was originally seeded as an
**authorized-but-unassigned** code (``AUTHORIZED_UNASSIGNED_CODES``), held by no
baseline role, because §19.7 authorized the code's existence and named no holder.

OWNER DECISION 2026-08-28: the holder question is answered — **School Admin holds
``admission.decide`` by default**, and super_admin enumerates it. The code moved
into ``OPERATIONAL_CANONICAL_CODES``, so the canonical matrix moved from 188 to
**190 rows (92/92/6)**. ``AUTHORIZED_UNASSIGNED_CODES`` is now **empty** and the
mechanism is retained for the next code declared ahead of its holder.
``TestAdmissionDecideOwnerDecision`` below papers the three constraints the owner
attached: it is an ordinary RBAC permission (no role-name branch), it is
grantable/revocable for any other role, and **Teacher does not receive it** —
enforced by the seed's pruning, not merely stated.

OWNER DECISION D-3B (salary protection, 2026-08-29): ``teachers.compensation.view``
was added to ``OPERATIONAL_CANONICAL_CODES`` — so super_admin enumerates it and
School Admin holds it during the transition (the owner ruled School Admin RETAINS
compensation visibility until a safe Director provisioning path exists). Teacher's
six-code spec omits it, and the convergence mechanism prunes a hand-grant, so
Teacher=NO is enforced. The canonical matrix moved from 190 to **192 rows
(93/93/6)**. ``TestCompensationViewOwnerDecision`` papers the constraints.

ADR-049 / ADR-050 (2026-12-05): the five S2+S3 finance codes authorized by
``FINANCE-S2-S3-IMPLEMENTATION-AUTHORIZATION-BRIEF-2026-12-05`` §2.4 joined
``OPERATIONAL_CANONICAL_CODES`` — no new role. The canonical matrix moved from
192 to **202 rows (98/98/6)**; Teacher still gets none of them.

S4 + S5 (2026-12-05): the two book-sale codes (``finance.book_sale_view`` +
``finance.book_sale_create``) joined ``OPERATIONAL_CANONICAL_CODES`` — no new
role. The canonical matrix moved from 202 to **206 rows (100/100/6)**; Teacher
still gets none of them.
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
from scripts.seed_identity_roles import (
    AUTHORIZED_UNASSIGNED_CODES,
    BASELINE_ROLES,
    OPERATIONAL_CANONICAL_CODES,
    main,
)

TOTAL_CANONICAL = 206  # 100+100+6 (S4+S5 two book-sale codes added 2026-12-05)
CANONICAL_BY_ROLE = {"super_admin": 100, "School Admin": 100, "Teacher": 6}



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
    def test_canonical_baseline_itself_is_206_assignments(self):
        total = sum(len(spec["permissions"]) for spec in BASELINE_ROLES)
        assert total == TOTAL_CANONICAL
        for spec in BASELINE_ROLES:
            assert len(spec["permissions"]) == CANONICAL_BY_ROLE[spec["name"]]
        # No duplicate code repeats within any single role spec (the
        # entity's add_permission would reject them).
        for spec in BASELINE_ROLES:
            codes = [str(code) for code in spec["permissions"]]
            assert len(set(codes)) == len(codes)

    def test_s2_s3_finance_codes_are_operational_but_not_teacher(self):
        # ADR-049/ADR-050 — five codes, no new role; Teacher gets none.
        s2_s3_codes = {
            "finance.billing_account_view",
            "finance.billing_account_create",
            "finance.billing_account_close",
            "finance.payment_allocate",
            "finance.allocation_view",
        }
        assert s2_s3_codes <= set(OPERATIONAL_CANONICAL_CODES)
        teacher = next(
            spec for spec in BASELINE_ROLES if spec["name"] == "Teacher"
        )
        assert s2_s3_codes.isdisjoint(set(teacher["permissions"]))

    def test_first_seed_creates_exactly_206_assignments(self, session):
        main(session)

        rows = _permission_rows(session)
        assert len(rows) == TOTAL_CANONICAL
        assert len(_roles_by_name(session)) == 3
        for role_name, expected in CANONICAL_BY_ROLE.items():
            assert len(_permissions_of(session, role_name)) == expected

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


class TestAdmissionDecideOwnerDecision:
    """OWNER DECISION 2026-08-28 — permission ``admission.decide`` / default
    holder **School Admin**.

    ADR-033 §19.7 authorized the code and named no holder, so ACT-21 seeded it
    as authorized-but-unassigned. The owner has now answered the holder
    question and attached three constraints, each papered below:

    1. it stays an **ordinary permission-driven RBAC capability** — it sits in
       ``OPERATIONAL_CANONICAL_CODES`` beside ``admission.view`` and is checked
       by the same ``require_permission`` dependency, so no business-logic
       branch anywhere reads a role *name*;
    2. it is **grantable/revocable for Receptionist or any other role** through
       the ordinary role/permission administration mechanism — the seed never
       touches non-baseline roles, so an operator's grant survives re-runs and
       an operator's revocation is not silently undone;
    3. **Teacher must not receive it by default** — Teacher's canonical list
       omits it AND the convergence mechanism prunes a hand-grant, so the
       default is *enforced*, not merely documented.
    """

    def test_school_admin_holds_it_by_default(self, session):
        main(session)

        assert "admission.decide" in _permissions_of(session, "School Admin")

    def test_super_admin_enumerates_it(self, session):
        # BR-AUTHZ-07 already bypasses every check for super_admin; the grant
        # row exists so the enumeration stays complete (L-2 / OPTION A).
        main(session)

        assert "admission.decide" in _permissions_of(session, "super_admin")

    def test_admission_decide_is_an_ordinary_permission_code(self):
        # PermissionCode is pattern-validated with no whitelist: granting it to
        # a Receptionist role needs no schema change and no code change.
        assert str(PermissionCode(value="admission.decide")) == "admission.decide"

    def test_exactly_the_two_operational_specs_hold_it(self):
        holders = {
            spec["name"]
            for spec in BASELINE_ROLES
            if "admission.decide" in [str(code) for code in spec["permissions"]]
        }
        assert holders == {"super_admin", "School Admin"}
        # The authorized-but-unassigned mechanism is retained for the *next*
        # code declared ahead of its holder; nothing sits in it today.
        assert AUTHORIZED_UNASSIGNED_CODES == []

    def test_teacher_does_not_hold_it_by_default(self, session):
        main(session)

        assert len(_permission_rows(session)) == TOTAL_CANONICAL
        assert "admission.decide" not in _permissions_of(session, "Teacher")

    def test_a_hand_grant_to_teacher_is_pruned(self, session):
        """Constraint 3 — the Teacher default is enforced, not merely stated."""
        main(session)
        _inject(session, "Teacher", "admission.decide")
        assert "admission.decide" in _permissions_of(session, "Teacher")
        assert len(_permission_rows(session)) == TOTAL_CANONICAL + 1

        main(session)

        assert "admission.decide" not in _permissions_of(session, "Teacher")
        assert len(_permission_rows(session)) == TOTAL_CANONICAL

    def test_it_is_grantable_to_any_other_role_and_survives_the_seed(self, session):
        """Constraint 2 — configurable for Receptionist or any other role.

        Pruning is scoped to baseline roles, so a grant made through the
        ordinary role/permission administration mechanism persists across
        re-runs. This is what "grantable for Receptionist" means concretely:
        no baseline-role composition decision is required."""
        main(session)
        from datetime import datetime, timezone

        from app.domains.identity.entities.role import Role
        from app.domains.shared.audit_info import AuditInfo

        repo = SqlAlchemyRoleRepository(session)
        receptionist = Role.create(
            name="Receptionist",
            description="Reception desk — operator-granted decide authority",
            audit_info=AuditInfo(created_at=datetime.now(timezone.utc)),
        )
        receptionist.add_permission(PermissionCode(value="admission.decide"))
        repo.add(receptionist)
        session.commit()

        main(session)

        again = repo.get_by_name("Receptionist")
        assert again is not None
        assert [str(code) for code in again.permissions] == ["admission.decide"]
        assert len(_permission_rows(session)) == TOTAL_CANONICAL + 1

    def test_it_is_revocable_and_the_seed_does_not_restore_it(self, session):
        """Constraint 2, revoke half — symmetric with the grant half."""
        main(session)
        from datetime import datetime, timezone

        from app.domains.identity.entities.role import Role
        from app.domains.shared.audit_info import AuditInfo

        repo = SqlAlchemyRoleRepository(session)
        role = Role.create(
            name="Receptionist",
            description="Reception desk",
            audit_info=AuditInfo(created_at=datetime.now(timezone.utc)),
        )
        role.add_permission(PermissionCode(value="admission.decide"))
        repo.add(role)
        session.commit()

        revoked = repo.get_by_name("Receptionist")
        assert revoked is not None
        revoked.remove_permission(PermissionCode(value="admission.decide"))
        repo.update(revoked)
        session.commit()

        main(session)

        after = repo.get_by_name("Receptionist")
        assert after is not None
        assert [str(code) for code in after.permissions] == []
        assert len(_permission_rows(session)) == TOTAL_CANONICAL


class TestCompensationViewOwnerDecision:
    """OWNER DECISION D-3B (2026-08-29) — permission
    ``teachers.compensation.view`` / salary protection.

    Compensation is a SEPARATE capability from ``teachers.view``. The owner
    ruled:

    * during the transition, existing **School Admin** RETAINS compensation
      visibility (School Admin -> YES) — the code is NOT removed before a safe
      School Admin -> Director migration path exists;
    * super_admin enumerates it (it lives in the shared operational matrix);
    * **Teacher -> NO** and **Receptionist -> NO** by default;
    * it stays an ordinary permission-driven RBAC capability — no role-name
      branch anywhere reads a role *name* to decide compensation access.

    Each constraint is papered below, and the Teacher default is *enforced* by
    the seed's convergence (a hand-grant is pruned), not merely stated.
    """

    def test_school_admin_holds_it_during_the_transition(self, session):
        main(session)

        assert "teachers.compensation.view" in _permissions_of(session, "School Admin")

    def test_super_admin_enumerates_it(self, session):
        main(session)

        assert "teachers.compensation.view" in _permissions_of(session, "super_admin")

    def test_teacher_does_not_hold_it_by_default(self, session):
        main(session)

        assert "teachers.compensation.view" not in _permissions_of(session, "Teacher")

    def test_compensation_view_is_an_ordinary_permission_code(self):
        # Pattern-validated 3-segment code, no whitelist: granting it needs no
        # schema change and no code change.
        assert (
            str(PermissionCode(value="teachers.compensation.view"))
            == "teachers.compensation.view"
        )

    def test_exactly_the_two_operational_specs_hold_it(self):
        holders = {
            spec["name"]
            for spec in BASELINE_ROLES
            if "teachers.compensation.view" in [str(code) for code in spec["permissions"]]
        }
        assert holders == {"super_admin", "School Admin"}

    def test_a_hand_grant_to_teacher_is_pruned(self, session):
        """Teacher=NO is enforced, not merely stated."""
        main(session)
        _inject(session, "Teacher", "teachers.compensation.view")
        assert "teachers.compensation.view" in _permissions_of(session, "Teacher")
        assert len(_permission_rows(session)) == TOTAL_CANONICAL + 1

        main(session)

        assert "teachers.compensation.view" not in _permissions_of(session, "Teacher")
        assert len(_permission_rows(session)) == TOTAL_CANONICAL

    def test_teachers_view_does_not_imply_compensation_view(self, session):
        """The whole point of D-3B: the two codes are independent. Teacher
        holds ``teachers.view`` and NOT ``teachers.compensation.view``."""
        main(session)
        teacher_codes = _permissions_of(session, "Teacher")
        assert "teachers.view" in teacher_codes
        assert "teachers.compensation.view" not in teacher_codes
