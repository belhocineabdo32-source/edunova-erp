from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LearningObjective:
    objective_id: str
    lesson_number: int
    unit_number: int
    level_number: int
    description: str
