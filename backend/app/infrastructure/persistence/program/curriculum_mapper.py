from __future__ import annotations

from datetime import datetime, timezone

from app.domains.program.entities.curriculum import Curriculum
from app.domains.program.identifiers import CurriculumId
from app.domains.program.value_objects.curriculum_code import CurriculumCode


def _now() -> datetime:
    return datetime.now(timezone.utc)


def row_to_curriculum(row) -> Curriculum:
    curriculum = Curriculum(
        id=CurriculumId(row["id"]),
        tenant_id=row["tenant_id"],
        program_id=row["program_id"],
        code=CurriculumCode(row["code"]),
        name=row["name"],
        description=row["description"],
        display_order=row["display_order"],
        is_active=row["is_active"],
        created_at=row["created_at"],
        created_by=row["created_by"],
        updated_at=row["updated_at"],
        updated_by=row["updated_by"],
    )
    curriculum._version = row["version"]
    curriculum._base_version = row["version"]
    return curriculum


def curriculum_to_row(curriculum: Curriculum, *, tenant_id: str) -> dict:
    """Aggregate → storage row. Zero-translation (ADR-031 §8): tenant_id and
    school_id are both the aggregate's tenant (ADR-027 — no drift)."""
    now = _now()
    return {
        "id": str(curriculum.id),
        "tenant_id": tenant_id,
        "school_id": tenant_id,
        "program_id": curriculum.program_id,
        "code": curriculum.code.value,
        "name": curriculum.name,
        "description": curriculum.description,
        "display_order": curriculum.display_order,
        "is_active": curriculum.is_active,
        "created_at": curriculum.created_at or now,
        "created_by": curriculum.created_by,
        "updated_at": curriculum.updated_at or now,
        "updated_by": curriculum.updated_by,
        "version": curriculum.version,
    }
