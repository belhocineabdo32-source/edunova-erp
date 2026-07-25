from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.domains.teaching.value_objects.homework_status import HomeworkStatus


@dataclass
class CurriculumProgress:
    student_id: str
    group_id: str
    lesson_completions: dict[int, bool] = field(default_factory=dict)
    homework_statuses: dict[str, HomeworkStatus] = field(default_factory=dict)
    participation_scores: dict[str, int] = field(default_factory=dict)
    skill_progress: dict[str, Any] = field(default_factory=dict)
    unit_completions: dict[int, bool] = field(default_factory=dict)
    teacher_observations: list[str] = field(default_factory=list)

    def record_lesson_completion(self, lesson_number: int) -> None:
        self.lesson_completions[lesson_number] = True

    def record_homework_status(self, homework_id: str, status: HomeworkStatus) -> None:
        self.homework_statuses[homework_id] = status

    def record_participation(self, session_id: str, score: int) -> None:
        self.participation_scores[session_id] = score

    def update_skill(self, skill_name: str, value: Any) -> None:
        self.skill_progress[skill_name] = value

    def add_observation(self, observation: str) -> None:
        self.teacher_observations.append(observation)

    def complete_unit(self, unit_number: int) -> None:
        self.unit_completions[unit_number] = True

    def is_unit_completed(self, unit_number: int) -> bool:
        return self.unit_completions.get(unit_number, False)
