from __future__ import annotations

from sqlalchemy.engine import RowMapping

from app.domains.identity.entities.role import Role
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.identifier import RoleId
from app.infrastructure.persistence.identity.mapper_common import (
    audit_info_to_row,
    row_to_audit_info,
    set_version,
)


def role_to_row(role: Role) -> dict[str, object]:
    row: dict[str, object] = {
        "id": str(role.id),
        "name": role.name,
        "tenant_id": role.tenant_id,
        "description": role.description,
        "is_system": role.is_system,
        "version": role.version,
    }
    row.update(audit_info_to_row(role.audit_info))
    return row


def role_permission_to_row(role_id: str, code: PermissionCode) -> dict[str, object]:
    return {"role_id": role_id, "permission_code": str(code)}


def row_to_role(row: RowMapping, permission_codes: list[str]) -> Role:
    role = Role(
        id=RoleId(row["id"]),
        name=row["name"],
        tenant_id=row.get("tenant_id"),
        description=row.get("description"),
        is_system=bool(row["is_system"]),
        permissions=[PermissionCode(value=code) for code in permission_codes],
        audit_info=row_to_audit_info(row),
    )
    set_version(role, row)
    return role
