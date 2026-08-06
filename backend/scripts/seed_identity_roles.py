"""Seed baseline Identity roles (ID-008 Phase 4).

Replaces the legacy RBAC seeds (seed_roles / seed_permissions /
seed_role_permissions): roles and permissions now live in the Identity
platform (identity_roles, identity_role_permissions). Idempotent — safe to
re-run.

Baseline:
- super_admin — system role, full platform access
- School Admin — full business module access
- Teacher — student + attendance access (required by teacher provisioning)
"""

from datetime import datetime, timezone

from app.db.session import SessionLocal
from app.domains.identity.entities.role import Role
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.audit_info import AuditInfo
from app.infrastructure.persistence.identity.role_repository import (
    SqlAlchemyRoleRepository,
)

BASELINE_ROLES = [
    {
        "name": "super_admin",
        "description": "Full access to the entire platform",
        "is_system": True,
        "permissions": [
            # Data-driven super-admin bypass (BR-AUTHZ-07) makes these
            # informational; the super_admin role bypasses every policy.
            # BCMP-010 (Students BC — ADR-037; NO delete code — R-1:
            # deactivation replaces delete)
            "students.view",
            "students.create",
            "students.update",
            "teachers.view",
            "teachers.create",
            "teachers.update",
            "teachers.delete",
            "teaching.record_attendance",
            # BCMP-006 (Admission BC — ADR-033; super_admin bypasses every
            # policy — BR-AUTHZ-07 — these are informational)
            "admission.view",
            "admission.create",
            "admission.cancel",
            "admission.enroll",
            # BCMP-007 (Assessment BC — ADR-034; super_admin bypasses every
            # policy — BR-AUTHZ-07 — these are informational)
            "assessment.view",
            "assessment.create",
            "assessment.update",
            "assessment.grade",
            "assessment.result",
            # BCMP-008 (Finance BC — ADR-035; super_admin bypasses every
            # policy — BR-AUTHZ-07 — these are informational)
            "finance.contract_view",
            "finance.contract_create",
            "finance.contract_cancel",
            "finance.invoice_view",
            "finance.invoice_create",
            "finance.payment_view",
            "finance.payment_record",
            # BCMP-009 (Subjects BC — ADR-036; super_admin bypasses every
            # policy — BR-AUTHZ-07 — these are informational; NO delete
            # code — ADR-036 R-1: deactivation replaces delete)
            "subjects.view",
            "subjects.create",
            "subjects.update",
        ],
    },
    {
        "name": "School Admin",
        "description": "School administrator — full business module access",
        "is_system": False,
        "permissions": [
            # BCMP-010 (Students BC — ADR-037; NO delete code — R-1:
            # deactivation replaces it)
            "students.view",
            "students.create",
            "students.update",
            "teachers.view",
            "teachers.create",
            "teachers.update",
            "teachers.delete",
            "academic_years.view",
            "academic_years.create",
            "academic_years.update",
            "academic_years.delete",
            "programs.view",
            "programs.create",
            "programs.update",
            "programs.delete",
            "classes.view",
            "classes.create",
            "classes.update",
            "classes.delete",
            "levels.view",
            "levels.create",
            "levels.update",
            "levels.delete",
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
            # BCMP-001 (Teaching BC — lessons API)
            "teaching.view",
            "teaching.create",
            "teaching.update",
        ],
    },
    {
        "name": "Teacher",
        "description": "Teacher — student + attendance access (required by teacher provisioning)",
        "is_system": False,
        "permissions": [
            "students.view",
            "students.update",
            "teachers.view",
            "attendance.view",
            "attendance.record",
            "teaching.record_attendance",
            # BCMP-001 (Teaching BC — lessons API)
            "teaching.view",
            "teaching.update",
        ],
    },
]


def main() -> None:
    db = SessionLocal()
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

            for code in spec["permissions"]:
                permission = PermissionCode(value=code)
                if not role.has_permission(permission):
                    role.add_permission(permission)

            repo.update(role)
            print(f"✓ Role '{spec['name']}' ready")

        db.commit()
        print("Done.")
    finally:
        db.close()


if __name__ == "__main__":
    main()