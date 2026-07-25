from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from app.domains.teaching.entities.curriculum_progress import CurriculumProgress
from app.domains.teaching.entities.homework import Homework
from app.domains.teaching.entities.learning_outcome import LearningOutcome
from app.domains.teaching.entities.lesson_progress import LessonProgress
from app.domains.teaching.entities.level_progress import LevelProgress
from app.domains.teaching.entities.teacher_note import TeacherNote
from app.domains.teaching.entities.teaching_progress import TeachingProgress
from app.domains.teaching.entities.unit_progress import UnitProgress
from app.domains.teaching.events.curriculum_progress_updated import (
    CurriculumProgressUpdated,
)
from app.domains.teaching.events.homework_assigned import HomeworkAssigned
from app.domains.teaching.events.homework_completed import HomeworkCompleted
from app.domains.teaching.events.learning_outcome_achieved import (
    LearningOutcomeAchieved,
)
from app.domains.teaching.events.lesson_completed import LessonCompleted
from app.domains.teaching.events.level_completed import LevelCompleted
from app.domains.teaching.events.level_ready import LevelReady
from app.domains.teaching.events.level_started import LevelStarted
from app.domains.teaching.events.session_consumed import SessionConsumed
from app.domains.teaching.events.unit_completed import UnitCompleted
from app.domains.teaching.events.unit_completion_signaled import UnitCompletionSignaled
from app.domains.teaching.events.unit_started import UnitStarted
from app.domains.teaching.exceptions.invalid_progress import InvalidProgressError
from app.domains.teaching.policies.completion_policy import CompletionPolicy
from app.domains.teaching.policies.progress_policy import ProgressPolicy
from app.domains.teaching.repositories.teaching_repository import TeachingRepository
from app.domains.teaching.value_objects.outcome_status import OutcomeStatus


class TeachingDomainService:
    def __init__(
        self,
        repository: TeachingRepository,
        progress_policy: ProgressPolicy | None = None,
        completion_policy: CompletionPolicy | None = None,
    ) -> None:
        self._repo = repository
        self._progress_policy = progress_policy or ProgressPolicy()
        self._completion_policy = completion_policy or CompletionPolicy()
        self._events: list[object] = []

    @property
    def events(self) -> list[object]:
        return list(self._events)

    def clear_events(self) -> None:
        self._events.clear()

    # ── Level Lifecycle ──────────────────────────────────────

    def start_level(self, group_id: str, level_number: int) -> LevelProgress:
        progress = self._get_or_create_progress(group_id)
        level = progress.add_level(level_number)
        self._repo.save_teaching_progress(progress)
        self._events.append(
            LevelStarted(group_id=group_id, level_number=level_number, started_at=level.started_at)  # type: ignore[arg-type]
        )
        return level

    def signal_level_ready(self, group_id: str, level_number: int) -> LevelProgress:
        progress = self._get_or_create_progress(group_id)
        level = progress.signal_level_ready(level_number)
        self._repo.save_teaching_progress(progress)
        self._events.append(
            LevelReady(group_id=group_id, level_number=level_number, ready_at=datetime.now(timezone.utc))
        )
        return level

    def complete_level(self, group_id: str, level_number: int) -> LevelCompleted:
        progress = self._get_or_create_progress(group_id)
        level = progress.complete_level(level_number)
        self._repo.save_teaching_progress(progress)
        event = LevelCompleted(
            group_id=group_id, level_number=level_number, completed_at=level.completed_at  # type: ignore[arg-type]
        )
        self._events.append(event)
        return event

    # ── Unit Lifecycle ───────────────────────────────────────

    def add_unit(self, group_id: str, level_number: int, unit_number: int) -> UnitProgress:
        progress = self._get_or_create_progress(group_id)
        level = progress._get_level(level_number)
        if not level:
            raise InvalidProgressError(f"Level {level_number} not found")
        unit = level.add_unit(unit_number)
        self._repo.save_teaching_progress(progress)
        self._events.append(
            UnitStarted(
                group_id=group_id, unit_number=unit_number,
                level_number=level_number, started_at=unit.started_at  # type: ignore[arg-type]
            )
        )
        return unit

    def complete_unit(self, group_id: str, level_number: int, unit_number: int) -> list[object]:
        progress = self._get_or_create_progress(group_id)
        level = progress._get_level(level_number)
        if not level:
            raise InvalidProgressError(f"Level {level_number} not found")
        unit = level.get_unit(unit_number)
        if not unit:
            raise InvalidProgressError(f"Unit {unit_number} not found in level {level_number}")
        if not self._progress_policy.can_complete_unit(unit):
            raise InvalidProgressError(
                f"Cannot complete unit {unit_number}: not all lessons completed"
            )
        progress.complete_unit(level_number, unit_number)
        self._repo.save_teaching_progress(progress)
        self._events.append(
            UnitCompleted(
                group_id=group_id, unit_number=unit_number,
                level_number=level_number, completed_at=unit.completed_at  # type: ignore[arg-type]
            )
        )
        curriculum_list = self._repo.list_curriculum_progress(group_id)
        student_ids = [cp.student_id for cp in curriculum_list]
        self._events.append(
            UnitCompletionSignaled(
                group_id=group_id, unit_number=unit_number,
                level_number=level_number, student_ids=student_ids
            )
        )
        return self._events

    # ── Session / Lesson ─────────────────────────────────────

    def consume_session(
        self, group_id: str, session_id: str,
        level_number: int, unit_number: int, lesson_number: int,
    ) -> LessonProgress:
        progress = self._get_or_create_progress(group_id)
        lesson = progress.consume_session(level_number, unit_number, lesson_number, session_id)
        self._repo.save_teaching_progress(progress)
        self._events.append(
            SessionConsumed(
                session_id=session_id, group_id=group_id,
                lesson_number=lesson_number, unit_number=unit_number,
                level_number=level_number,
            )
        )
        return lesson

    def complete_lesson(
        self, group_id: str, level_number: int,
        unit_number: int, lesson_number: int,
        session_ids: list[str],
    ) -> LessonCompleted:
        progress = self._get_or_create_progress(group_id)
        progress.complete_lesson(level_number, unit_number, lesson_number, session_ids)
        self._repo.save_teaching_progress(progress)
        event = LessonCompleted(
            group_id=group_id, lesson_number=lesson_number,
            unit_number=unit_number, level_number=level_number,
            session_ids=tuple(session_ids),
        )
        self._events.append(event)
        return event

    # ── Homework ─────────────────────────────────────────────

    def assign_homework(
        self, session_id: str, group_id: str,
        description: str, due_date: datetime,
    ) -> Homework:
        homework = Homework(
            homework_id=str(uuid.uuid4()),
            session_id=session_id, group_id=group_id,
            description=description, due_date=due_date,
        )
        self._repo.save_homework(homework)
        self._events.append(
            HomeworkAssigned(
                homework_id=homework.homework_id, session_id=session_id,
                group_id=group_id, description=description, due_date=due_date,
            )
        )
        return homework

    def submit_homework(self, homework_id: str, student_id: str) -> None:
        homework = self._repo.get_homework(homework_id)
        if not homework:
            raise InvalidProgressError(f"Homework {homework_id} not found")
        homework.record_submission(student_id)
        self._repo.save_homework(homework)

    def complete_homework(self, homework_id: str, student_id: str) -> None:
        homework = self._repo.get_homework(homework_id)
        if not homework:
            raise InvalidProgressError(f"Homework {homework_id} not found")
        homework.mark_completed(student_id)
        self._repo.save_homework(homework)
        self._events.append(
            HomeworkCompleted(
                homework_id=homework_id, student_id=student_id,
                group_id=homework.group_id,
            )
        )

    # ── CurriculumProgress (per-student) ─────────────────────

    def record_curriculum_progress(
        self, student_id: str, group_id: str,
        lesson_number: int,
        skill_scores: dict[str, Any] | None = None,
        homework_status: str | None = None,
        participation: int | None = None,
        observation: str | None = None,
    ) -> None:
        progress = self._repo.get_curriculum_progress(student_id, group_id)
        if not progress:
            progress = CurriculumProgress(student_id=student_id, group_id=group_id)
        progress.record_lesson_completion(lesson_number)
        if skill_scores:
            for skill, value in skill_scores.items():
                progress.update_skill(skill, value)
        if observation:
            progress.add_observation(observation)
        self._repo.save_curriculum_progress(progress)
        self._events.append(
            CurriculumProgressUpdated(
                student_id=student_id, group_id=group_id,
                lesson_number=lesson_number,
                skill_scores=skill_scores or {},
                homework_status=homework_status or "not_submitted",
            )
        )

    def auto_update_curriculum_progress(
        self, group_id: str, lesson_number: int,
    ) -> None:
        curriculum_list = self._repo.list_curriculum_progress(group_id)
        for cp in curriculum_list:
            cp.record_lesson_completion(lesson_number)
            self._repo.save_curriculum_progress(cp)
            self._events.append(
                CurriculumProgressUpdated(
                    student_id=cp.student_id, group_id=group_id,
                    lesson_number=lesson_number,
                    skill_scores={},
                    homework_status="not_submitted",
                )
            )

    # ── Teacher Notes ────────────────────────────────────────

    def add_teacher_note(
        self, group_id: str, content: str,
        session_id: str | None = None,
        student_id: str | None = None,
    ) -> TeacherNote:
        note = TeacherNote(
            note_id=str(uuid.uuid4()),
            session_id=session_id, student_id=student_id,
            group_id=group_id, content=content,
        )
        self._repo.save_teacher_note(note)
        return note

    # ── Learning Outcomes ────────────────────────────────────

    def record_learning_outcome(
        self, student_id: str, objective_id: str,
        lesson_number: int, unit_number: int, level_number: int,
        status: OutcomeStatus,
    ) -> LearningOutcome:
        outcome = LearningOutcome(
            outcome_id=str(uuid.uuid4()),
            student_id=student_id, objective_id=objective_id,
            lesson_number=lesson_number, unit_number=unit_number,
            level_number=level_number, status=status,
        )
        self._repo.save_learning_outcome(outcome)
        self._events.append(
            LearningOutcomeAchieved(
                outcome_id=outcome.outcome_id, student_id=student_id,
                objective_id=objective_id, lesson_number=lesson_number,
                status=status,
            )
        )
        return outcome

    # ── Queries ──────────────────────────────────────────────

    def get_teaching_progress(self, group_id: str) -> TeachingProgress | None:
        return self._repo.get_teaching_progress(group_id)

    def get_curriculum_progress(
        self, student_id: str, group_id: str,
    ) -> CurriculumProgress | None:
        return self._repo.get_curriculum_progress(student_id, group_id)

    def list_curriculum_progress(self, group_id: str) -> list[CurriculumProgress]:
        return self._repo.list_curriculum_progress(group_id)

    # ── WorkflowStepHandler ──────────────────────────────────

    def handle_workflow_step(self, group_id: str, step_name: str, payload: dict[str, Any]) -> None:
        if step_name == "start_level":
            self.start_level(group_id, int(payload["level_number"]))
        elif step_name == "add_unit":
            self.add_unit(group_id, int(payload["level_number"]), int(payload["unit_number"]))
        elif step_name == "complete_level":
            self.complete_level(group_id, int(payload["level_number"]))
        elif step_name == "complete_unit":
            self.complete_unit(group_id, int(payload["level_number"]), int(payload["unit_number"]))
        else:
            raise InvalidProgressError(f"Unknown workflow step: {step_name}")

    # ── Private helpers ──────────────────────────────────────

    def _get_or_create_progress(self, group_id: str) -> TeachingProgress:
        progress = self._repo.get_teaching_progress(group_id)
        if not progress:
            progress = TeachingProgress(group_id=group_id)
            self._repo.save_teaching_progress(progress)
        return progress
