from app.db.session import SessionLocal
from app.models.role import Role
from app.repositories.role_repository import RoleRepository

print("Seeder started...")
ROLES = [
    {
        "name": "Super Admin",
        "description": "Full access to the entire platform",
    },
    {
        "name": "School Admin",
        "description": "School administrator",
    },
    {
        "name": "Teacher",
        "description": "Teacher",
    },
    {
        "name": "Accountant",
        "description": "Accountant",
    },
    {
        "name": "Receptionist",
        "description": "Receptionist",
    },
    {
        "name": "Student",
        "description": "Student",
    },
    {
        "name": "Parent",
        "description": "Parent",
    },
]


def main():
    print("1. Opening database...")
    db = SessionLocal()

    try:
        print("2. Creating repository...")
        repo = RoleRepository(db)

        print("3. Loop starting...")

        for role_data in ROLES:
            print(f"4. Processing: {role_data['name']}")

            role = repo.get_by_name(role_data["name"])

            print("5. Query completed")

            if role:
                print(f"✓ {role.name} already exists")
                continue

            print("6. Creating role...")

            repo.create(
                Role(
                    name=role_data["name"],
                    description=role_data["description"],
                )
            )

            print(f"✅ Created {role_data['name']}")

        print("7. Done.")

    except Exception:
        import traceback

        traceback.print_exc()

    finally:
        db.close()
        print("DB closed")


if __name__ == "__main__":
    print("Calling main()...")
    main()
