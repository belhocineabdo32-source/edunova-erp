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

Baseline:
- super_admin — system role, full platform access (27 canonical codes;
  informational rows only — BR-AUTHZ-07 bypass)
- School Admin — full business module access (55 canonical codes)
- Teacher — student + attendance access (8 canonical codes)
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
    # BCMP-001 (Teaching BC — lessons API)
    "teaching.view",
    "teaching.create",
    "teaching.update",
]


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

        db.commit()
        print("Done.")
    finally:
        if owns_session:
            db.close()


if __name__ == "__main__":
    main()
