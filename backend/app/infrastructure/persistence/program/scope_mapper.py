from __future__ import annotations

from datetime import datetime, timezone

from app.domains.program.entities.scope import Scope
from app.domains.program.identifiers import ScopeId
from app.domains.program.value_objects.scope_code import ScopeCode


def _now() -> datetime:
    return datetime.now(timezone.utc)


def row_to_scope(row) -> Scope:
    scope = Scope(
        id=ScopeId(row["id"]),
        tenant_id=row["tenant_id"],
        level_id=row["level_id"],
        code=ScopeCode(row["code"]),
        name=row["name"],
        description=row["description"],
        display_order=row["display_order"],
        is_active=row["is_active"],
        created_at=row["created_at"],
        created_by=row["created_by"],
        updated_at=row["updated_at"],
        updated_by=row["updated_by"],
    )
    scope._version = row["version"]
    scope._base_version = row["version"]
    return scope


def scope_to_row(scope: Scope, *, tenant_id: str) -> dict:
    """Aggregate → storage row. Zero-translation (ADR-031 §8): tenant_id and
    school_id are both the aggregate's tenant (ADR-027 — no drift)."""
    now = _now()
    return {
        "id": str(scope.id),
        "tenant_id": tenant_id,
        "school_id": tenant_id,
        "level_id": scope.level_id,
        "code": scope.code.value,
        "name": scope.name,
        "description": scope.description,
        "display_order": scope.display_order,
        "is_active": scope.is_active,
        "created_at": scope.created_at or now,
        "created_by": scope.created_by,
        "updated_at": scope.updated_at or now,
        "updated_by": scope.updated_by,
        "version": scope.version,
    }
