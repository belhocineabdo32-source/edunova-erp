from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.engine import RowMapping

from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.shared.identifier import UserId


def audit_info_to_row(audit_info: AuditInfo) -> dict[str, object]:
    return {
        "created_at": audit_info.created_at,
        "updated_at": audit_info.updated_at,
        "created_by": str(audit_info.created_by) if audit_info.created_by else None,
        "updated_by": str(audit_info.updated_by) if audit_info.updated_by else None,
        "deleted_at": audit_info.deleted_at,
        "deleted_by": str(audit_info.deleted_by) if audit_info.deleted_by else None,
    }


def row_to_audit_info(row: RowMapping) -> AuditInfo:
    return AuditInfo(
        created_at=to_utc(row["created_at"]),
        updated_at=as_utc(row.get("updated_at")),
        created_by=UserId(row["created_by"]) if row.get("created_by") else None,
        updated_by=UserId(row["updated_by"]) if row.get("updated_by") else None,
        deleted_at=as_utc(row.get("deleted_at")),
        deleted_by=UserId(row["deleted_by"]) if row.get("deleted_by") else None,
    )


def set_version(aggregate: object, row: RowMapping) -> None:
    token = ConcurrencyToken(version=row["version"])
    object.__setattr__(aggregate, "_concurrency_token", token)
    object.__setattr__(aggregate, "_base_token", token)


def as_utc(value: datetime | None) -> datetime | None:
    if value is None or value.tzinfo is not None:
        return value
    return value.replace(tzinfo=timezone.utc)


def to_utc(value: datetime) -> datetime:
    return as_utc(value) or value
