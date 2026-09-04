from __future__ import annotations

from datetime import datetime

from app.domains.subject.entities.subject import Subject
from app.domains.subject.identifiers import SubjectId


def row_to_subject(row) -> Subject:
    """Zero-translation mapper (ADR-036 §12): the ratified columns map
    1:1 (is_active boolean verbatim — no enum, no translation). Restores
    BOTH the current version and the base version the row was read at
    (ConcurrencyToken P4 — BCMP-002/003/004/005/006/007/008 mapper
    precedent). ``school_id`` is not part of the aggregate (ADR-027
    mirror; tenant_id is authoritative)."""
    subject = Subject(
        id=SubjectId(row["id"]),
        tenant_id=row["tenant_id"],
        code=row["code"],
        name=row["name"],
        token=row["token"],
        description=row["description"],
        display_order=row["display_order"],
        color=row["color"],
        icon=row["icon"],
        is_active=row["is_active"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    subject._version = row["version"]
    subject._base_version = row["version"]
    return subject


def subject_to_row(subject: Subject, *, tenant_id: str) -> dict:
    """Aggregate -> storage row. ``tenant_id`` AND the legacy
    ``school_id`` are both written from the aggregate's tenant (ADR-027 —
    school_id IS tenant_id; single writer, no drift — BCMP-004/008
    mapper precedent)."""
    return {
        "id": str(subject.id),
        "school_id": tenant_id,
        "code": subject.code,
        "name": subject.name,
        "token": subject.token,
        "description": subject.description,
        "display_order": subject.display_order,
        "color": subject.color,
        "icon": subject.icon,
        "is_active": subject.is_active,
        "created_at": subject.created_at,
        "created_by": None,
        "updated_at": subject.updated_at or datetime.now(),
        "updated_by": None,
        "tenant_id": tenant_id,
        "version": subject.version,
    }