from __future__ import annotations

from sqlalchemy.engine import RowMapping

from app.domains.identity.entities.credential import Credential
from app.domains.identity.entities.user import User
from app.domains.identity.identifiers import CredentialId
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.password_hash import PasswordHash
from app.domains.identity.value_objects.username import Username
from app.domains.shared.identifier import PersonId, UserId
from app.infrastructure.persistence.identity.mapper_common import (
    as_utc,
    audit_info_to_row,
    row_to_audit_info,
    set_version,
    to_utc,
)


def user_to_row(user: User) -> dict[str, object]:
    row: dict[str, object] = {
        "id": str(user.id),
        "email": str(user.email),
        "username": str(user.username) if user.username else None,
        "person_id": str(user.person_id) if user.person_id else None,
        "status": user.status,
        "version": user.version,
    }
    row.update(audit_info_to_row(user.audit_info))
    return row


def credential_to_row(credential: Credential, user_id: str) -> dict[str, object]:
    return {
        "id": str(credential.id),
        "user_id": user_id,
        "credential_type": credential.credential_type,
        "password_hash": str(credential.password_hash),
        "password_version": credential.password_version,
        "password_changed_at": credential.password_changed_at,
        "password_expires_at": credential.password_expires_at,
        "failed_attempts": credential.failed_attempts,
        "locked_until": credential.locked_until,
        "is_active": credential.is_active,
        "version": 1,
    }


def row_to_user(row: RowMapping, credentials: list[Credential]) -> User:
    user = User(
        id=UserId(row["id"]),
        email=Email(value=row["email"]),
        username=Username(value=row["username"]) if row.get("username") else None,
        person_id=PersonId(row["person_id"]) if row.get("person_id") else None,
        status=row["status"],
        credentials=credentials,
        audit_info=row_to_audit_info(row),
    )
    set_version(user, row)
    return user


def row_to_credential(row: RowMapping) -> Credential:
    return Credential(
        id=CredentialId(row["id"]),
        credential_type=row["credential_type"],
        password_hash=PasswordHash(value=row["password_hash"]),
        password_version=row["password_version"],
        password_changed_at=to_utc(row["password_changed_at"]),
        password_expires_at=as_utc(row.get("password_expires_at")),
        failed_attempts=row["failed_attempts"],
        locked_until=as_utc(row.get("locked_until")),
        is_active=bool(row["is_active"]),
    )
