from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from math import ceil

from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.teaching.events.lesson_cancelled import LessonCancelled
from app.domains.teaching.events.lesson_completed import LessonCompleted
from app.domains.teaching.events.lesson_postponed import LessonPostponed
from app.domains.teaching.events.lesson_scheduled import LessonScheduled
from app.domains.teaching.events.lesson_started import LessonStarted
from app.domains.teaching.events.level_completed import LevelCompleted
from app.domains.teaching.events.level_midpoint import LevelMidpoint
from app.domains.teaching.events.teacher_replaced import TeacherReplaced
from app.domains.teaching.events.unit_completed import UnitCompleted
from app.domains.teaching.exceptions.invalid_lesson_state import InvalidLessonStateError
from app.domains.teaching.value_objects.lesson_status import LessonStatus


@dataclass(kw_only=True)
class Lesson(AggregateRoot[str]):
    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    group_id: str
    lesson_number: int
    unit_number: int | None = None
    level_code: str = ""
    program_code: str = ""
    teacher_id: str = ""
    teacher_name: str = ""
    date: datetime | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    topic: str | None = None
    materials_covered: str | None = None
    teacher_notes: str | None = None
    substitute_teacher_id: str | None = None
    substitute_teacher_name: str | None = None
    postponement_reason: str | None = None
    cancellation_reason: str | None = None
    status: str = LessonStatus.SCHEDULED

    unit_last_lesson_number: int | None = None
    level_last_lesson_number: int | None = None

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    @staticmethod
    def create(
        group_id: str,
        lesson_number: int,
        level_code: str,
        program_code: str,
        teacher_id: str,
        teacher_name: str,
        unit_number: int | None = None,
        date: datetime | None = None,
        start_time: datetime | None = None,
        unit_last_lesson_number: int | None = None,
        level_last_lesson_number: int | None = None,
        lesson_id: str | None = None,
    ) -> Lesson:
        import uuid

        if lesson_number < 1:
            raise ValueError("Lesson number must be positive")
        if not level_code:
            raise ValueError("Level code is required")
        if not program_code:
            raise ValueError("Program code is required")

        lesson = Lesson(
            id=lesson_id or str(uuid.uuid4()),
            group_id=group_id,
            lesson_number=lesson_number,
            unit_number=unit_number,
            level_code=level_code,
            program_code=program_code,
            teacher_id=teacher_id,
            teacher_name=teacher_name,
            date=date,
            start_time=start_time,
            status=LessonStatus.SCHEDULED,
            unit_last_lesson_number=unit_last_lesson_number,
            level_last_lesson_number=level_last_lesson_number,
        )

        lesson.record_event(
            LessonScheduled(
                aggregate_id=lesson.id,
                aggregate_type="Lesson",
                lesson_id=lesson.id,
                group_id=group_id,
                lesson_number=lesson_number,
                level_code=level_code,
                program_code=program_code,
                teacher_id=teacher_id,
                date=date,
                start_time=start_time,
            )
        )

        return lesson

    def begin(self) -> None:
        LessonStatus.validate_transition(self.status, LessonStatus.IN_PROGRESS)
        self.status = LessonStatus.IN_PROGRESS
        self._increment_version()
        self.record_event(
            LessonStarted(
                aggregate_id=self.id,
                aggregate_type="Lesson",
                lesson_id=self.id,
                group_id=self.group_id,
                lesson_number=self.lesson_number,
                teacher_id=self.teacher_id,
                started_at=datetime.now(timezone.utc),
            )
        )

    def complete(
        self,
        topic: str,
        materials_covered: str,
        end_time: datetime | None = None,
        teacher_id: str = "",
    ) -> None:
        LessonStatus.validate_transition(self.status, LessonStatus.COMPLETED)

        if teacher_id and teacher_id != self.teacher_id and teacher_id != self.substitute_teacher_id:
            raise InvalidLessonStateError(
                self.status, LessonStatus.COMPLETED,
            )

        if not topic:
            raise ValueError("Topic is required to complete a lesson")
        if not materials_covered:
            raise ValueError("Materials covered is required to complete a lesson")

        self.topic = topic
        self.materials_covered = materials_covered
        self.end_time = end_time or datetime.now(timezone.utc)
        self.status = LessonStatus.COMPLETED
        self._increment_version()

        self.record_event(
            LessonCompleted(
                aggregate_id=self.id,
                aggregate_type="Lesson",
                lesson_id=self.id,
                group_id=self.group_id,
                lesson_number=self.lesson_number,
                level_code=self.level_code,
                program_code=self.program_code,
                unit_number=self.unit_number,
                teacher_id=teacher_id or self.teacher_id,
                topic=topic,
                materials_covered=materials_covered,
                completed_at=self.end_time,
            )
        )

        self._check_milestones()

    def _check_milestones(self) -> None:
        now = datetime.now(timezone.utc)

        if (
            self.unit_number is not None
            and self.unit_last_lesson_number is not None
            and self.lesson_number == self.unit_last_lesson_number
        ):
            self.record_event(
                UnitCompleted(
                    aggregate_id=self.id,
                    aggregate_type="Lesson",
                    lesson_id=self.id,
                    program_code=self.program_code,
                    level_code=self.level_code,
                    unit_number=self.unit_number,
                    completed_at=now,
                )
            )

        if self.level_last_lesson_number is not None:
            mid_target = ceil(self.level_last_lesson_number * 50 / 100)
            if abs(self.lesson_number - mid_target) <= 1:
                self.record_event(
                    LevelMidpoint(
                        aggregate_id=self.id,
                        aggregate_type="Lesson",
                        lesson_id=self.id,
                        program_code=self.program_code,
                        level_code=self.level_code,
                        completed_at=now,
                    )
                )

        if (
            self.level_last_lesson_number is not None
            and self.lesson_number == self.level_last_lesson_number
        ):
            self.record_event(
                LevelCompleted(
                    aggregate_id=self.id,
                    aggregate_type="Lesson",
                    lesson_id=self.id,
                    program_code=self.program_code,
                    level_code=self.level_code,
                    completed_at=now,
                )
            )

    def cancel(self, reason: str | None = None) -> None:
        LessonStatus.validate_transition(self.status, LessonStatus.CANCELLED)
        self.cancellation_reason = reason
        self.status = LessonStatus.CANCELLED
        self._increment_version()
        self.record_event(
            LessonCancelled(
                aggregate_id=self.id,
                aggregate_type="Lesson",
                lesson_id=self.id,
                group_id=self.group_id,
                lesson_number=self.lesson_number,
                reason=reason,
            )
        )

    def postpone(self, reason: str | None = None) -> None:
        LessonStatus.validate_transition(self.status, LessonStatus.POSTPONED)
        self.postponement_reason = reason
        self.status = LessonStatus.POSTPONED
        self._increment_version()
        self.record_event(
            LessonPostponed(
                aggregate_id=self.id,
                aggregate_type="Lesson",
                lesson_id=self.id,
                group_id=self.group_id,
                lesson_number=self.lesson_number,
                reason=reason,
            )
        )

    def reschedule(self, date: datetime, start_time: datetime) -> None:
        LessonStatus.validate_transition(self.status, LessonStatus.SCHEDULED)
        self.date = date
        self.start_time = start_time
        self.status = LessonStatus.SCHEDULED
        self._increment_version()
        self.record_event(
            LessonScheduled(
                aggregate_id=self.id,
                aggregate_type="Lesson",
                lesson_id=self.id,
                group_id=self.group_id,
                lesson_number=self.lesson_number,
                level_code=self.level_code,
                program_code=self.program_code,
                teacher_id=self.teacher_id,
                date=date,
                start_time=start_time,
            )
        )

    def replace_teacher(
        self, substitute_teacher_id: str, substitute_teacher_name: str
    ) -> None:
        if LessonStatus.is_terminal(self.status):
            raise InvalidLessonStateError(self.status, "replace_teacher")
        original_teacher_id = self.teacher_id
        self.substitute_teacher_id = substitute_teacher_id
        self.substitute_teacher_name = substitute_teacher_name
        self._increment_version()
        self.record_event(
            TeacherReplaced(
                aggregate_id=self.id,
                aggregate_type="Lesson",
                lesson_id=self.id,
                group_id=self.group_id,
                lesson_number=self.lesson_number,
                original_teacher_id=original_teacher_id,
                substitute_teacher_id=substitute_teacher_id,
            )
        )

    def is_completed(self) -> bool:
        return self.status == LessonStatus.COMPLETED

    def is_cancelled(self) -> bool:
        return self.status == LessonStatus.CANCELLED

    def is_terminal(self) -> bool:
        return LessonStatus.is_terminal(self.status)
