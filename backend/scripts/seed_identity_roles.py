"""Seed baseline Identity roles (ID-008 Phase 4).

Replaces the legacy RBAC seeds (seed_roles / seed_permissions /
seed_role_permissions): roles and permissions now live in the Identity
platform (identity_roles, identity_role_permissions).

CONVERGENT — the seed is the canonical source of truth for the baseline
roles' permission sets (RELEASE HARDENING PHASE 2):

- permissions missing from the canonical matrix are ADDED;
- permissions present on a baseline role but absent from its canonical
  matrix are PRUNED (obsolete rows such as the legacy students.delete /
  subjects.delete assignments are removed);
- roles NOT in BASELINE_ROLES (and their permissions) are never touched;
- the DB unique strategy is the composite primary key
  (role_id, permission_code) — the seed never needs to deduplicate
  (see migration b7e5c2a94d31);
- idempotent: re-running against canonical state changes nothing.

Baseline (canonical matrix 100/100/6 after ADR-049/ADR-050 added the five
S2+S3 finance codes and S4+S5 added the two book-sale codes to the shared
operational matrix; D-3B earlier added ``teachers.compensation.view``):
- super_admin — system role, full platform access (100 canonical codes;
  informational rows only — BR-AUTHZ-07 bypass)
- School Admin — full business module access (100 canonical codes)
- Teacher — student + attendance VIEW access (6 canonical codes; NO
  compensation — D-3B)

Also declared: ``AUTHORIZED_UNASSIGNED_CODES`` — permission codes a governance
source has authorized but no baseline role holds. Currently
``admission.decide`` (ADR-033 §19.7, seeded by ACT-21). It is intentionally in
no role spec, so it adds no ``identity_role_permissions`` row and leaves every
canonical count unchanged; who holds it is GD-5's decision.
"""

from collections.abc import Sequence
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.domains.identity.entities.role import Role
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.audit_info import AuditInfo
from app.infrastructure.persistence.identity.role_repository import (
    SqlAlchemyRoleRepository,
)

# The complete existing operational permission matrix (56 codes + 8 ADR-044
# Phase 1 codes = 64) — the authoritative canonical set for operational
# roles. The super_admin role enumerates the SAME full matrix so that
# /users/me reflects every existing operational permission (Governed act:
# SUPER_ADMIN — FULL EXISTING PERMISSION ENUMERATION). Enumeration-only: the
# data-driven super-admin bypass (BR-AUTHZ-07) and all authorization checks
# are unchanged.
OPERATIONAL_CANONICAL_CODES: list[str] = [
    # BCMP-010 (Students BC — ADR-037; NO delete code — R-1:
    # deactivation replaces it)
    "students.view",
    "students.create",
    "students.update",
    "teachers.view",
    "teachers.create",
    "teachers.update",
    # OWNER DECISION D-3B (salary protection): compensation is a SEPARATE
    # capability from ``teachers.view``. Reading a teacher's ``salary`` (at
    # the API response boundary AND in the UI) now requires this canonical
    # code — ``teachers.view`` alone no longer exposes it. It lives in the
    # shared operational matrix, so super_admin enumerates it and School
    # Admin holds it during the transition (the owner ruled School Admin
    # RETAINS compensation visibility until a safe Director provisioning
    # path exists). Teacher's 6-code spec below intentionally OMITS it, and
    # ``_reconcile_permissions`` prunes any hand-grant to Teacher, so the
    # Teacher=NO / Receptionist=NO defaults are enforced, not merely stated.
    # No role-name branch is introduced anywhere — this is an ordinary
    # permission checked by the same ``require_permission`` machinery.
    "teachers.compensation.view",
    # BCMP-015 (Teacher BC — ADR-041 RT-1: deactivation replaces
    # delete — ``teachers.delete`` REMOVED)
    "academic_years.view",
    "academic_years.create",
    "academic_years.update",
    "programs.view",
    "programs.create",
    "programs.update",
    "programs.delete",
    "classes.view",
    "classes.create",
    "classes.update",
    "levels.view",
    "levels.create",
    "levels.update",
    "levels.delete",
    # ADR-044 Phase 1 (Q1 — Curriculum BC; Q3 — Scope BC): minimum
    # authorization to protect the new configuration surfaces, following the
    # existing per-domain permission-code convention (no new role created).
    "curriculum.view",
    "curriculum.create",
    "curriculum.update",
    "curriculum.delete",
    "scopes.view",
    "scopes.create",
    "scopes.update",
    "scopes.delete",
    # ADR-044 Phase 2 (Books Configuration — Q-B8 RESOLVED by the
    # Implementation Authorization Act): exactly books.view (read) +
    # books.manage (all configuration operations). NO finer-grained write
    # codes, NO books.delete; roles other than Super Admin / School Admin
    # receive none of these codes.
    "books.view",
    "books.manage",
    # ADR-045 T1 (TQ18 — template management family): minimum permissions
    # for generic Template Management; certificate/document/report families
    # are NOT created (separate authorization per phase).
    "template.view",
    "template.create",
    "template.update",
    "template.publish",
    "template.retire",
    # ADR-045 T2 (TQ18 — report + operational-form families): Reports and
    # Operational Forms are distinct surfaces with their own capabilities.
    # certificate.*/document.*/qr.* are NOT created (separate authorization).
    "report.view",
    "report.create",
    "report.update",
    "report.generate",
    "report.export",
    "operational_form.view",
    "operational_form.create",
    "operational_form.update",
    "operational_form.generate",
    # ADR-045 T3 (TQ18 — document family): generic Official Document
    # foundation. finalize reuses document.generate (part of the generation
    # workflow). certificate.*/receipt.*/qr.* are NOT created (T4/T5/T7).
    "document.view",
    "document.generate",
    "document.download",
    # ADR-045 T5 (TQ18 — receipt family): Payment Receipt workflow.
    # Print reuses receipt.download (manual browser action — documented).
    # certificate.*/qr.*/payroll.* are NOT created.
    "receipt.view",
    "receipt.generate",
    "receipt.download",
    # ADR-045 T4 (TQ18 — certificate family): independent from template
    # management (Issuer != Template Manager, Q4). No qr.* (T7).
    "certificate.view",
    "certificate.issue",
    "certificate.revoke",
    "certificate.reissue",
    "certificate.download",
    "groups.view",
    "groups.create",
    "groups.update",
    "groups.delete",
    "enrollments.view",
    "enrollments.create",
    "enrollments.update",
    "enrollments.delete",
    "subjects.view",
    "subjects.create",
    "subjects.update",
    # BCMP-009 (Subjects BC — ADR-036; NO subjects.delete —
    # ADR-036 R-1: deactivation replaces delete)
    "attendance.view",
    "attendance.create",
    "attendance.record",
    "teaching.record_attendance",
    # BCMP-006 (Admission BC — ADR-033)
    "admission.view",
    "admission.create",
    "admission.cancel",
    "admission.enroll",
    # ADR-033 §19.7 — the ONE new code Amendment A1 authorized. The OWNER
    # DECISION of 2026-08-28 settled the holder question GD-5 had left open:
    # School Admin holds it by default. It lives in this canonical list rather
    # than in a role-specific block precisely so it stays an ordinary
    # permission — see the note above ``AUTHORIZED_UNASSIGNED_CODES``.
    "admission.decide",
    # BCMP-007 (Assessment BC — ADR-034)
    "assessment.view",
    "assessment.create",
    "assessment.update",
    "assessment.grade",
    "assessment.result",
    # BCMP-008 (Finance BC — ADR-035)
    "finance.contract_view",
    "finance.contract_create",
    "finance.contract_cancel",
    "finance.invoice_view",
    "finance.invoice_create",
    "finance.payment_view",
    "finance.payment_record",
    # BCMP-014 (Finance v1.1 refunds — ADR-040 §14)
    "finance.refund_view",
    "finance.refund_create",
    # ADR-049 / ADR-050 (S2 + S3 — billing accounts + allocation): the
    # five codes authorized by FINANCE-S2-S3-IMPLEMENTATION-AUTHORIZATION-
    # BRIEF-2026-12-05 §2.4. No new role; account payments reuse
    # ``finance.payment_record`` (E-5) and membership reuses
    # ``finance.billing_account_create`` (E-3).
    "finance.billing_account_view",
    "finance.billing_account_create",
    "finance.billing_account_close",
    "finance.payment_allocate",
    "finance.allocation_view",
    # S5 (F-DP-04) — book sales: the only two new codes; no new role.
    "finance.book_sale_create",
    "finance.book_sale_view",
    # BCMP-001 (Teaching BC — lessons API)
    "teaching.view",
    "teaching.create",
    "teaching.update",
]


# ADR-033 §19.7 — the ONE new permission code the Amendment A1 admission
# pipeline is allowed to introduce: "ACT-17 through ACT-22 may create **no**
# permission code beyond ``admission.decide``". ACT-21 declared it here.
#
# 2026-08-28 — OWNER DECISION. This list is now EMPTY, and that is the change.
# ``admission.decide`` moved into ``OPERATIONAL_CANONICAL_CODES`` above, so
# **School Admin holds it by default** and super_admin enumerates it. The
# holder question GD-5 owned is answered; the code's existence was already
# authorized by §19.7, which named no holder.
#
# The owner's decision carries three constraints, and each is satisfied by
# *where* the code was placed rather than by any new mechanism:
#
#   * ``admission.decide`` stays a NORMAL RBAC permission. It is one string in
#     the same list as ``admission.view``, checked by the same
#     ``require_permission`` dependency and the same ``policies.py`` subset
#     test. There is no role-name branch anywhere: grep the backend for
#     ``"School Admin"`` and it appears in this seed's baseline spec and
#     nowhere in business logic;
#   * it is GRANTABLE and REVOCABLE for Receptionist or any other role through
#     the role administration surface — ``POST /roles/{id}/permissions`` and
#     ``DELETE /roles/{id}/permissions/{code}``, added 2026-08-28 for exactly
#     this requirement. ``PermissionCode`` is pattern-validated with no
#     whitelist, so no catalogue needs updating to grant it;
#   * TEACHER DOES NOT RECEIVE IT. The ``Teacher`` spec below enumerates six
#     codes and this is not one of them. Because ``_reconcile_permissions``
#     prunes any code absent from a baseline role's canonical matrix, a
#     ``admission.decide`` row granted to ``Teacher`` by hand is removed the
#     next time this seed runs — the default is enforced, not merely stated.
#     Roles absent from ``BASELINE_ROLES`` (a Receptionist an operator
#     creates) are never touched by the seed, so an operator grant there
#     survives every re-run.
#
# The constant and the reporting loop in ``main()`` are retained deliberately:
# they are the mechanism by which a future §19.7-style code can be declared
# before its holder is decided, and emptying the list is the honest way to
# record that this particular question is now closed.
AUTHORIZED_UNASSIGNED_CODES: list[str] = []


BASELINE_ROLES: list[dict[str, Any]] = [
    {
        "name": "super_admin",
        "description": "Full access to the entire platform",
        "is_system": True,
        # SUPER_ADMIN — FULL EXISTING PERMISSION ENUMERATION (governed act):
        # the canonical enumeration now equals the complete operational
        # matrix (same list as School Admin) so /users/me reflects every
        # existing operational permission. Enumeration-only — BR-AUTHZ-07
        # bypass and all authorization checks are unchanged.
        "permissions": OPERATIONAL_CANONICAL_CODES,
    },
    {
        "name": "School Admin",
        "description": "School administrator — full business module access",
        "is_system": False,
        "permissions": OPERATIONAL_CANONICAL_CODES,
    },
    {
        "name": "Teacher",
        "description": "Teacher — student + attendance VIEW access (Attendance Actor & RBAC decision: attendance is recorded by Reception/Admission staff; teachers view only where permitted)",
        "is_system": False,
        "permissions": [
            "students.view",
            "students.update",
            "teachers.view",
            "attendance.view",
            # BCMP-001 (Teaching BC — lessons API)
            "teaching.view",
            "teaching.update",
        ],
    },
]


def _canonical_codes(spec: dict[str, Any]) -> list[PermissionCode]:
    """Build the canonical permission list for one baseline role spec."""
    return [PermissionCode(value=code) for code in spec["permissions"]]


def _reconcile_permissions(
    role: Role, spec: dict[str, Any], codes: Sequence[PermissionCode]
) -> None:
    """Converge ``role`` to its canonical permission set.

    Only the role's permission rows are reconciled — the role's own
    attributes (name, scope, description, is_system, assignments) are
    never touched. Pruning is limited to codes absent from the canonical
    matrix, so legitimate permissions are preserved (BCMP-015: the
    obsolete ``teachers.delete`` code is pruned from legacy DBs by this
    exact mechanism).
    """
    for code in list(role.permissions):
        if code not in codes:
            role.remove_permission(code)
            print(f"  ✂ Pruned obsolete permission '{code}' from '{spec['name']}'")
    for code in codes:
        if not role.has_permission(code):
            role.add_permission(code)
            print(f"  ➕ Added missing permission '{code}' to '{spec['name']}'")


def main(db: Session | None = None) -> None:
    """Seed the canonical Identity RBAC baseline (convergent).

    ``db`` is injectable for tests; defaults to the application
    SessionLocal when run as a CLI operator step.
    """
    owns_session = db is None
    db = db or SessionLocal()
    try:
        repo = SqlAlchemyRoleRepository(db)

        for spec in BASELINE_ROLES:
            role = repo.get_by_name(spec["name"])

            if role is None:
                now = datetime.now(timezone.utc)
                role = Role.create(
                    name=spec["name"],
                    description=spec["description"],
                    is_system=spec["is_system"],
                    audit_info=AuditInfo(created_at=now),
                )
                repo.add(role)
                db.flush()
                print(f"✅ Created role '{spec['name']}'")

            _reconcile_permissions(role, spec, _canonical_codes(spec))
            repo.update(role)
            print(f"✓ Role '{spec['name']}' ready")

        # ADR-033 §19.7 (ACT-21): report any authorized-but-unassigned code so
        # an operator running the seed can see that the vocabulary exists and
        # that no baseline role was granted it here. Empty since the
        # 2026-08-28 owner decision assigned ``admission.decide``; the loop is
        # retained for the next code declared ahead of its holder.
        for code in AUTHORIZED_UNASSIGNED_CODES:
            print(
                f"ℹ Authorized permission code '{code}' is declared but "
                "assigned to NO baseline role — naming a holder is a "
                "role-composition decision, not this seed's"
            )

        db.commit()
        print("Done.")
    finally:
        if owns_session:
            db.close()


if __name__ == "__main__":
    main()
