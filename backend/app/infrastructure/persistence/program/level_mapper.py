from __future__ import annotations

from datetime import datetime, timezone

from app.domains.program.entities.level import Level
from app.domains.program.identifiers import LevelId
from app.domains.program.value_objects.level_code import LevelCode


def _now() -> datetime:
    return datetime.now(timezone.utc)


def row_to_level(row) -> Level:
    level = Level(
        id=LevelId(row["id"]),
        tenant_id=row["tenant_id"],
        curriculum_id=row["curriculum_id"],
        code=LevelCode(row["code"]),
        name=row["name"],
        description=row["description"],
        display_order=row["display_order"],
        is_active=row["is_active"],
        created_at=row["created_at"],
        created_by=row["created_by"],
        updated_at=row["updated_at"],
        updated_by=row["updated_by"],
    )
    # ConcurrencyToken (P4): restore BOTH _version and _base_version
    # (BCMP-002 enrollment-mapper precedent).
    level._version = row["version"]
    level._base_version = row["version"]
    return level


def level_to_row(level: Level, *, tenant_id: str) -> dict:
    """Aggregate → storage row. Zero-translation (ADR-031 §8): tenant_id and
    school_id are both the aggregate's tenant (ADR-027 — no drift)."""
    now = _now()
    return {
        "id": str(level.id),
        "tenant_id": tenant_id,
        "school_id": tenant_id,
        "curriculum_id": level.curriculum_id,
        "code": level.code.value,
        "name": level.name,
        "description": level.description,
        "display_order": level.display_order,
        "is_active": level.is_active,
        "created_at": level.created_at or now,
        "created_by": level.created_by,
        "updated_at": level.updated_at or now,
        "updated_by": level.updated_by,
        "version": level.version,
    }
