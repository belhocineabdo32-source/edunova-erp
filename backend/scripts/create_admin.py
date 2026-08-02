"""Bootstrap the platform super admin in Identity (ID-008).

Idempotent provisioning:

1. Identity user (identity_users + identity_credentials) with the initial
   credential, ACTIVE so it can authenticate immediately,
2. the ``super_admin`` system role (identity_roles) if missing,
3. a tenant-scoped role assignment (identity_role_assignments) granting
   super_admin in the first school's tenant (ADR-027 membership),
4. a legacy ``users`` row (sentinel hash) so the business layer keeps its
   FK anchor — teachers/students reference users.id. Nothing authenticates
   against the legacy table anymore.
"""

from datetime import datetime, timezone

from app.db.session import SessionLocal
from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.entities.user import User as IdentityUser
from app.domains.identity.value_objects.email import Email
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
from app.models.school import School
from app.models.user import User as LegacyUser
from app.services.teacher_service import LEGACY_AUTH_DISABLED_HASH

ADMIN_EMAIL = "admin@edunova.com"
ADMIN_PASSWORD = "Admin123!"

db = SessionLocal()

try:
    school = db.query(School).first()

    if school is None:
        print("❌ No school found. Create a school first.")
        exit()

    now = datetime.now(timezone.utc)
    user_repo = SqlAlchemyUserRepository(db)
    role_repo = SqlAlchemyRoleRepository(db)
    assignment_repo = SqlAlchemyRoleAssignmentRepository(db)

    # 1. Identity user with initial credential
    existing = user_repo.get_by_email(Email(value=ADMIN_EMAIL))
    if existing is None:
        hasher = Argon2Hasher()
        user = IdentityUser.create(
            email=Email(value=ADMIN_EMAIL),
            password_hash=hasher.hash(ADMIN_PASSWORD),
            audit_info=AuditInfo(created_at=now),
        )
        user.activate(now)
        user_repo.add(user)
        db.flush()

    identity_user = user_repo.get_by_email(Email(value=ADMIN_EMAIL))
    if identity_user is None:
        print("❌ Failed to provision the identity user.")
        exit()

    # 2. super_admin system role
    role = role_repo.get_by_name("super_admin")
    if role is None:
        role = Role.create(
            name="super_admin",
            is_system=True,
            audit_info=AuditInfo(created_at=now),
        )
        role_repo.add(role)
        db.flush()

    # 3. Tenant membership via role assignment (ADR-027 §4)
    if not assignment_repo.exists_active_by_user_and_role(
        identity_user.id, role.id
    ):
        assignment = RoleAssignment.create(
            user_id=identity_user.id,
            role_id=role.id,
            tenant_id=school.id,
            audit_info=AuditInfo(created_at=now),
        )
        assignment_repo.add(assignment)
        db.flush()

    # 4. Legacy FK anchor (no usable credential)
    legacy = db.query(LegacyUser).filter(LegacyUser.email == ADMIN_EMAIL).first()
    if legacy is None:
        db.add(
            LegacyUser(
                school_id=school.id,
                first_name="System",
                last_name="Administrator",
                email=ADMIN_EMAIL,
                phone="0550000000",
                password_hash=LEGACY_AUTH_DISABLED_HASH,
                is_active=True,
                is_superuser=True,
            )
        )

    db.commit()

    print("✅ Admin provisioned successfully (Identity + legacy FK anchor).")
    print(f"Email: {ADMIN_EMAIL}")
    print(f"Password: {ADMIN_PASSWORD}")

finally:
    db.close()