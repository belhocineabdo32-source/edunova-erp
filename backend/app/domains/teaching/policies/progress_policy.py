from __future__ import annotations

from app.domains.teaching.entities.unit_progress import UnitProgress
from app.domains.teaching.value_objects.progress_status import ProgressStatus


class ProgressPolicy:
    @staticmethod
    def can_complete_unit(unit: UnitProgress) -> bool:
        if unit.status == ProgressStatus.COMPLETED:
            return False
        if not unit.lessons:
            return False
        return all(l.status == ProgressStatus.COMPLETED for l in unit.lessons)
