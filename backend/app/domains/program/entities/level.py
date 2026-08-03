from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.domains.program.events.level_created import LevelCreated
from app.domains.program.events.level_deleted import LevelDeleted
from app.domains.program.events.level_updated import LevelUpdated
from app.domains.program.exceptions import InvalidLevelConfigurationError
from app.domains.program.identifiers import LevelId
from app.domains.program.value_objects.level_code import LevelCode
from app.domains.shared.aggregate_root import AggregateRoot

# Ratified mutable attributes (ADR-031 §4.3 — legacy LevelService parity:
# program_id is reparentable via PUT; code unique per program).
_MUTABLE_DETAILS = frozenset(
    {
        "program_id",
        "code",
        "name",
        "description",
        "display_order",
        "is_active",
    }
)


@dataclass(kw_only=True)
class Level(AggregateRoot[LevelId]):
    """Production-anchored Level aggregate (ADR-031 §4.3) — 1:1 with the live
    ``levels`` table. References ``Program`` via ``program_id`` identity only
    (no navigation, no ORM relationship in the domain layer). No
    ``sequence_number`` (production is ``display_order``), no book/assessment
    concepts (fabricated vocab — rejected)."""

    tenant_id: str
    program_id: str
    code: LevelCode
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
        level_id: LevelId | None = None,
    ) -> Level:
        level = Level(
            id=level_id or LevelId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            program_id=program_id,
            code=LevelCode(code),
            name=name,
            description=description,
            display_order=display_order,
            is_active=is_active,
        )
        level.record_event(
            LevelCreated(
                aggregate_id=str(level.id),
                aggregate_type="Level",
                level_id=level.id,
                program_id=program_id,
                tenant_id=tenant_id,
                code=level.code.value,
                name=name,
                description=description,
                display_order=display_order,
                is_active=is_active,
            )
        )
        return level

    def apply_update(self, changes: dict[str, Any]) -> None:
        """Ratified detail updates (ADR-031 §4.3). ``is_active`` is a plain
        togglable field (legacy parity) — no lifecycle transitions."""
        unknown = set(changes) - _MUTABLE_DETAILS
        if unknown:
            raise InvalidLevelConfigurationError(
                f"Unsupported level fields: {sorted(unknown)}"
            )
        changed: dict[str, tuple[Any, Any]] = {}
        for field_name, new_value in changes.items():
            if field_name == "code":
                new_value = LevelCode(new_value).value
                old_value = self.code.value
            else:
                old_value = getattr(self, field_name)
            if old_value == new_value:
                continue
            if field_name == "code":
                self.code = LevelCode(new_value)
            else:
                setattr(self, field_name, new_value)
            changed[field_name] = (old_value, new_value)
        if changed:
            self._increment_version()
            self.record_event(
                LevelUpdated(
                    aggregate_id=str(self.id),
                    aggregate_type="Level",
                    level_id=self.id,
                    program_id=self.program_id,
                    tenant_id=self.tenant_id,
                    changed=changed,
                )
            )

    def mark_deleted(self) -> None:
        """Delete flow (ADR-031 §4.5) — reference guard at the repository
        level (ConflictError → 409). No state restriction."""
        self._increment_version()
        self.record_event(
            LevelDeleted(
                aggregate_id=str(self.id),
                aggregate_type="Level",
                level_id=self.id,
                program_id=self.program_id,
                tenant_id=self.tenant_id,
            )
        )