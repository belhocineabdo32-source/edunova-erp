from __future__ import annotations

from datetime import datetime

from app.domains.classes.entities.classes import Class
from app.domains.classes.identifiers import ClassId


def row_to_class(row) -> Class:
    """Zero-translation mapper (ADR-039 §12): the ratified columns map
    1:1 (no enums — R-8 N/A; boolean ``is_active`` stored verbatim).
    Restores BOTH the current version and the base version the row was
    read at (ConcurrencyToken P4 — BCMP-002…011 mapper precedent).
    ``school_id`` is not part of the aggregate (ADR-027 mirror;
    tenant_id is authoritative)."""
    entity = Class(
        id=ClassId(row["id"]),
        tenant_id=row["tenant_id"],
        program_id=row["program_id"],
        academic_year_id=row["academic_year_id"],
        code=row["code"],
        name=row["name"],
        description=row["description"],
        capacity=row["capacity"],
        display_order=row["display_order"],
        is_active=row["is_active"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    entity._version = row["version"]
    entity._base_version = row["version"]
    return entity


def class_to_row(entity: Class, *, tenant_id: str) -> dict:
    """Aggregate -> storage row. ``tenant_id`` AND the legacy
    ``school_id`` are both written from the aggregate's tenant (ADR-027
    — school_id IS tenant_id; single writer, no drift — BCMP-008/009/
    010/011 mapper precedent). The legacy audit columns ``created_by`` /
    ``updated_by`` stay NULL on every ratified write (legacy
    ``ClassService`` parity — the ratified API never carried them;
    ADR-039 §9 request/response bodies unchanged)."""
    return {
        "id": str(entity.id),
        "school_id": tenant_id,
        "program_id": entity.program_id,
        "academic_year_id": entity.academic_year_id,
        "code": entity.code,
        "name": entity.name,
        "description": entity.description,
        "capacity": entity.capacity,
        "display_order": entity.display_order,
        "is_active": entity.is_active,
        "created_at": entity.created_at,
        "updated_at": entity.updated_at or datetime.now(),
        "tenant_id": tenant_id,
        "version": entity.version,
    }