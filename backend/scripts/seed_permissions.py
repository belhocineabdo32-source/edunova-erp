from app.db.session import SessionLocal
from app.models.permission import Permission
from app.repositories.permission_repository import PermissionRepository


PERMISSIONS = [
    # Users
    ("users.view", "View users"),
    ("users.create", "Create users"),
    ("users.update", "Update users"),
    ("users.delete", "Delete users"),
    # Roles
    ("roles.view", "View roles"),
    ("roles.assign", "Assign roles"),
    # Students
    ("students.view", "View students"),
    ("students.create", "Create students"),
    ("students.update", "Update students"),
    ("students.delete", "Delete students"),
    # Teachers
    ("teachers.view", "View teachers"),
    ("teachers.create", "Create teachers"),
    ("teachers.update", "Update teachers"),
    ("teachers.delete", "Delete teachers"),
    # Classes
    ("classes.view", "View classes"),
    ("classes.create", "Create classes"),
    ("classes.update", "Update classes"),
    ("classes.delete", "Delete classes"),
    # Subjects
    ("subjects.view", "View subjects"),
    ("subjects.create", "Create subjects"),
    ("subjects.update", "Update subjects"),
    ("subjects.delete", "Delete subjects"),
    # Attendance
    ("attendance.view", "View attendance"),
    ("attendance.manage", "Manage attendance"),
    # Grades
    ("grades.view", "View grades"),
    ("grades.manage", "Manage grades"),
    # Payments
    ("payments.view", "View payments"),
    ("payments.create", "Create payments"),
    ("payments.update", "Update payments"),
    # Reports
    ("reports.view", "View reports"),
    ("reports.export", "Export reports"),
]


def main():

    db = SessionLocal()

    try:
        repo = PermissionRepository(db)

        for name, description in PERMISSIONS:
            permission = repo.get_by_name(name)

            if permission:
                print(f"✓ {name}")
                continue

            repo.create(
                Permission(
                    name=name,
                    description=description,
                )
            )

            print(f"Created {name}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
