from __future__ import annotations

from datetime import datetime, timezone

from app.domains.group.entities.group import Group
from app.domains.group.value_objects.group_status import GroupStatus
from app.domains.shared.identifier import GroupId


def _now() -> datetime:
    return datetime.now(timezone.utc)


def row_to_group(row) -> Group:
    group = Group(
        id=GroupId(row["id"]),
        tenant_id=row["tenant_id"],
        subject_id=row["subject_id"],
        program_id=row["program_id"],
        level_id=row["level_id"],
        book_package_id=row.get("book_package_id"),
        code=row["code"],
        segment=row.get("segment"),
        legacy_source_code=row.get("legacy_source_code"),
        name=row["name"],
        branch=row["branch"],
        min_capacity=row["min_capacity"],
        max_capacity=row["max_capacity"],
        status=GroupStatus(row["status"]),
        is_active=row["is_active"],
        created_at=row["created_at"],
        created_by=row["created_by"],
        updated_at=row["updated_at"],
        updated_by=row["updated_by"],
    )
    # ConcurrencyToken (P4): restore BOTH the current version and the base
    # version the row was read at (BCMP-002 enrollment-mapper precedent).
    group._version = row["version"]
    group._base_version = row["version"]
    return group


def group_to_row(group: Group, *, tenant_id: str) -> dict:
    """Aggregate → storage row. Zero-translation mapper (ADR-030 §8):
    ``tenant_id`` and ``school_id`` are both written from the aggregate's
    tenant (ADR-027 — school_id IS tenant_id; single writer ⇒ no drift)."""
    now = _now()
    return {
        "id": str(group.id),
        "tenant_id": tenant_id,
        "school_id": tenant_id,
        "subject_id": group.subject_id,
        "program_id": group.program_id,
        "level_id": group.level_id,
        "book_package_id": group.book_package_id,
        "code": group.code,
        "segment": group.segment,
        "legacy_source_code": group.legacy_source_code,
        "name": group.name,
        "branch": group.branch,
        "min_capacity": group.min_capacity,
        "max_capacity": group.max_capacity,
        "status": group.status.value,  # enum NAME token = storage vocabulary
        "is_active": group.is_active,
        "created_at": group.created_at or now,
        "created_by": group.created_by,
        "updated_at": group.updated_at or now,
        "updated_by": group.updated_by,
        "version": group.version,
    }
