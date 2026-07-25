from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.teaching.entities.unit_progress import UnitProgress
from app.domains.teaching.exceptions.invalid_progress import InvalidProgressError
from app.domains.teaching.value_objects.progress_status import ProgressStatus


@dataclass
class LevelProgress:
    level_number: int
    units: list[UnitProgress] = field(default_factory=list)
    status: ProgressStatus = ProgressStatus.NOT_STARTED
    started_at: datetime | None = None
    completed_at: datetime | None = None

    def add_unit(self, unit_number: int) -> UnitProgress:
        if self.status == ProgressStatus.COMPLETED:
            raise InvalidProgressError("Level is already completed")
        existing = [u for u in self.units if u.unit_number == unit_number]
        if existing:
            raise InvalidProgressError(f"Unit {unit_number} already exists")
        unit = UnitProgress(unit_number=unit_number)
        self.units.append(unit)
        if self.status == ProgressStatus.NOT_STARTED:
            self.status = ProgressStatus.IN_PROGRESS
            self.started_at = datetime.now(timezone.utc)
        return unit

    def complete_unit(self, unit_number: int) -> UnitProgress:
        unit = self.get_unit(unit_number)
        if not unit:
            raise InvalidProgressError(f"Unit {unit_number} not found")
        return unit.complete()

    def signal_ready(self) -> None:
        if self.status == ProgressStatus.COMPLETED:
            raise InvalidProgressError("Level is already completed")
        if not self.units:
            raise InvalidProgressError("Cannot ready level with no units")
        if not all(u.status == ProgressStatus.COMPLETED for u in self.units):
            raise InvalidProgressError("All units must be completed before level can be ready")
        self.status = ProgressStatus.READY_FOR_COMPLETION

    def complete(self) -> LevelProgress:
        if self.status == ProgressStatus.COMPLETED:
            raise InvalidProgressError("Level is already completed")
        if self.status != ProgressStatus.READY_FOR_COMPLETION:
            raise InvalidProgressError(
                "Level must be authorized by Workflow before completion. "
                "Teaching cannot complete a level independently (BR-056)."
            )
        self.status = ProgressStatus.COMPLETED
        self.completed_at = datetime.now(timezone.utc)
        return self

    def get_unit(self, unit_number: int) -> UnitProgress | None:
        for u in self.units:
            if u.unit_number == unit_number:
                return u
        return None

    def get_active_unit(self) -> UnitProgress | None:
        for u in self.units:
            if u.status == ProgressStatus.IN_PROGRESS:
                return u
        return None
