from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.domains.program.events.curriculum_created import CurriculumCreated
from app.domains.program.events.curriculum_deleted import CurriculumDeleted
from app.domains.program.events.curriculum_updated import CurriculumUpdated
from app.domains.program.exceptions import InvalidCurriculumConfigurationError
from app.domains.program.identifiers import CurriculumId
from app.domains.program.value_objects.curriculum_code import CurriculumCode
from app.domains.shared.aggregate_root import AggregateRoot

# ADR-044 Phase 1 (Q1) — ratified mutable attributes mirror the Program
# surface (Program/Level parity): code, name, description, display_order,
# boolean is_active only. NO status enum, no book/assessment/pricing fields.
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
class Curriculum(AggregateRoot[CurriculumId]):
    """ADR-044 Phase 1 (Q1) — Curriculum aggregate: tenant-scoped, belongs to
    exactly one Program (Program → 0..N Curriculum). References ``Program``
    via ``program_id`` identity only (Level-aggregate convention)."""

    tenant_id: str
    program_id: str
    code: CurriculumCode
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
        program_id: str,
        code: str,
        name: str,
        description: str | None = None,
        display_order: int = 1,
        is_active: bool = True,
        curriculum_id: CurriculumId | None = None,
    ) -> Curriculum:
        curriculum = Curriculum(
            id=curriculum_id or CurriculumId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            program_id=program_id,
            code=CurriculumCode(code),
            name=name,
            description=description,
            display_order=display_order,
            is_active=is_active,
        )
        curriculum.record_event(
            CurriculumCreated(
                aggregate_id=str(curriculum.id),
                aggregate_type="Curriculum",
                curriculum_id=curriculum.id,
                program_id=program_id,
                tenant_id=tenant_id,
                code=curriculum.code.value,
                name=name,
                description=description,
                display_order=display_order,
                is_active=is_active,
            )
        )
        return curriculum

    def apply_update(self, changes: dict[str, Any]) -> None:
        """Ratified detail updates. ``is_active`` is a plain togglable field
        (Program/Level parity) — no lifecycle transitions."""
        unknown = set(changes) - _MUTABLE_DETAILS
        if unknown:
            raise InvalidCurriculumConfigurationError(
                f"Unsupported curriculum fields: {sorted(unknown)}"
            )
        changed: dict[str, tuple[Any, Any]] = {}
        for field_name, new_value in changes.items():
            if field_name == "code":
                new_value = CurriculumCode(new_value).value
                old_value = self.code.value
            else:
                old_value = getattr(self, field_name)
            if old_value == new_value:
                continue
            if field_name == "code":
                self.code = CurriculumCode(new_value)
            else:
                setattr(self, field_name, new_value)
            changed[field_name] = (old_value, new_value)
        if changed:
            self._increment_version()
            self.record_event(
                CurriculumUpdated(
                    aggregate_id=str(self.id),
                    aggregate_type="Curriculum",
                    curriculum_id=self.id,
                    program_id=self.program_id,
                    tenant_id=self.tenant_id,
                    changed=changed,
                )
            )

    def mark_deleted(self) -> None:
        """Delete flow — reference guard at the repository level (a
        curriculum with levels → ConflictError → 409)."""
        self._increment_version()
        self.record_event(
            CurriculumDeleted(
                aggregate_id=str(self.id),
                aggregate_type="Curriculum",
                curriculum_id=self.id,
                program_id=self.program_id,
                tenant_id=self.tenant_id,
            )
        )
