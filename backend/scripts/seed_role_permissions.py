from app.db.session import SessionLocal

from app.models.role_permission import RolePermission

from app.repositories.role_repository import RoleRepository
from app.repositories.permission_repository import PermissionRepository
from app.repositories.role_permission_repository import RolePermissionRepository

ROLE_PERMISSIONS = {
    "Super Admin": ["*"],
    "School Admin": [
        # Users
        "users.view",
        "users.create",
        "users.update",
        "users.delete",
        # Roles
        "roles.view",
        "roles.assign",
        # Students
        "students.view",
        "students.create",
        "students.update",
        "students.delete",
        # Teachers
        "teachers.view",
        "teachers.create",
        "teachers.update",
        "teachers.delete",
        # Classes
        "classes.view",
        "classes.create",
        "classes.update",
        "classes.delete",
        # Subjects
        "subjects.view",
        "subjects.create",
        "subjects.update",
        "subjects.delete",
        # Attendance
        "attendance.view",
        "attendance.manage",
        # Grades
        "grades.view",
        "grades.manage",
        # Payments
        "payments.view",
        "payments.create",
        "payments.update",
        # Reports
        "reports.view",
        "reports.export",
    ],
    "Teacher": [
        "students.view",
        "attendance.view",
        "attendance.manage",
        "grades.view",
        "grades.manage",
        "classes.view",
        "subjects.view",
    ],
    "Receptionist": [
        "students.view",
        "students.create",
        "students.update",
        "payments.view",
        "payments.create",
    ],
    "Accountant": [
        "payments.view",
        "payments.create",
        "payments.update",
        "reports.view",
        "reports.export",
    ],
    "Student": [
        "attendance.view",
        "grades.view",
    ],
    "Parent": [
        "attendance.view",
        "grades.view",
    ],
}


def main():

    db = SessionLocal()

    try:
        role_repo = RoleRepository(db)
        permission_repo = PermissionRepository(db)
        repo = RolePermissionRepository(db)

        all_permissions = permission_repo.get_all()

        for role_name, permissions in ROLE_PERMISSIONS.items():
            role = role_repo.get_by_name(role_name)

            if not role:
                print(f"Role {role_name} not found")
                continue

            if permissions == ["*"]:
                permissions = [p.name for p in all_permissions]

            for permission_name in permissions:
                permission = permission_repo.get_by_name(permission_name)

                if not permission:
                    print(f"Permission {permission_name} not found")
                    continue

                if repo.exists_by_role_and_permission(role.id, permission.id):
                    continue

                repo.create(
                    RolePermission(
                        role_id=role.id,
                        permission_id=permission.id,
                    )
                )

                print(f"{role.name} -> {permission.name}")

        print("\nDone!")

    finally:
        db.close()
