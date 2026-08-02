from __future__ import annotations

from sqlalchemy.engine import RowMapping

from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.identifiers import RoleAssignmentId
from app.domains.shared.identifier import RoleId, UserId
from app.infrastructure.persistence.identity.mapper_common import (
    as_utc,
    audit_info_to_row,
    row_to_audit_info,
    set_version,
)


def role_assignment_to_row(assignment: RoleAssignment) -> dict[str, object]:
    row: dict[str, object] = {
        "id": str(assignment.id),
        "user_id": str(assignment.user_id),
        "role_id": str(assignment.role_id),
        "tenant_id": assignment.tenant_id,
        "valid_from": assignment.valid_from,
        "valid_until": assignment.valid_until,
        "revoked_at": assignment.revoked_at,
        "version": assignment.version,
    }
    row.update(audit_info_to_row(assignment.audit_info))
    return row


def row_to_role_assignment(row: RowMapping) -> RoleAssignment:
    assignment = RoleAssignment(
        id=RoleAssignmentId(row["id"]),
        user_id=UserId(row["user_id"]),
        role_id=RoleId(row["role_id"]),
        tenant_id=row.get("tenant_id"),
        valid_from=as_utc(row.get("valid_from")),
        valid_until=as_utc(row.get("valid_until")),
        revoked_at=as_utc(row.get("revoked_at")),
        audit_info=row_to_audit_info(row),
    )
    set_version(assignment, row)
    return assignment
