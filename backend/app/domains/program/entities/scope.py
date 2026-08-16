from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.domains.program.events.scope_created import ScopeCreated
from app.domains.program.events.scope_deleted import ScopeDeleted
from app.domains.program.events.scope_updated import ScopeUpdated
from app.domains.program.exceptions import InvalidScopeConfigurationError
from app.domains.program.identifiers import ScopeId
from app.domains.program.value_objects.scope_code import ScopeCode
from app.domains.shared.aggregate_root import AggregateRoot

# ADR-044 Phase 1 (Q3) — ratified mutable attributes mirror the Level
# surface: code, name, description, display_order, boolean is_active only.
# School-specific labels (Unit / Chapter / Scope) are expressed via the
# configured code/name — no hard-coded structure vocabulary.
_MUTABLE_DETAILS = frozenset(
    {
        "code",
        "name",
        "description",
        "display_order",
        "is_active",
    }
)


@dataclass(kw_only=True)
class Scope(AggregateRoot[ScopeId]):
    """ADR-044 Phase 1 (Q3) — Scope/Unit aggregate: tenant-scoped, belongs to
    exactly ONE Level (Level → 0..N Scope). Represents academic curriculum
    scope — NOT the lesson-level ``unit_number`` label."""

    tenant_id: str
    level_id: str
    code: ScopeCode
    name: str
    description: str | None = None
    display_order: int = 1
    is_active: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        level_id: str,
        code: str,
        name: str,
        description: str | None = None,
        display_order: int = 1,
        is_active: bool = True,
        scope_id: ScopeId | None = None,
    ) -> Scope:
        scope = Scope(
            id=scope_id or ScopeId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            level_id=level_id,
            code=ScopeCode(code),
            name=name,
            description=description,
            display_order=display_order,
            is_active=is_active,
        )
        scope.record_event(
            ScopeCreated(
                aggregate_id=str(scope.id),
                aggregate_type="Scope",
                scope_id=scope.id,
                level_id=level_id,
                tenant_id=tenant_id,
                code=scope.code.value,
                name=name,
                description=description,
                display_order=display_order,
                is_active=is_active,
            )
        )
        return scope

    def apply_update(self, changes: dict[str, Any]) -> None:
        """Ratified detail updates. ``is_active`` is a plain togglable field
        (Level parity) — no lifecycle transitions."""
        unknown = set(changes) - _MUTABLE_DETAILS
        if unknown:
            raise InvalidScopeConfigurationError(
                f"Unsupported scope fields: {sorted(unknown)}"
            )
        changed: dict[str, tuple[Any, Any]] = {}
        for field_name, new_value in changes.items():
            if field_name == "code":
                new_value = ScopeCode(new_value).value
                old_value = self.code.value
            else:
                old_value = getattr(self, field_name)
            if old_value == new_value:
                continue
            if field_name == "code":
                self.code = ScopeCode(new_value)
            else:
                setattr(self, field_name, new_value)
            changed[field_name] = (old_value, new_value)
        if changed:
            self._increment_version()
            self.record_event(
                ScopeUpdated(
                    aggregate_id=str(self.id),
                    aggregate_type="Scope",
                    scope_id=self.id,
                    level_id=self.level_id,
                    tenant_id=self.tenant_id,
                    changed=changed,
                )
            )

    def mark_deleted(self) -> None:
        """Delete flow — scopes have no children (no reference gate)."""
        self._increment_version()
        self.record_event(
            ScopeDeleted(
                aggregate_id=str(self.id),
                aggregate_type="Scope",
                scope_id=self.id,
                level_id=self.level_id,
                tenant_id=self.tenant_id,
            )
        )
