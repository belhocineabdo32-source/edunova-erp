from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from app.domains.assessment.entities.assessment_note import AssessmentNote
from app.domains.assessment.entities.assessment_result import AssessmentResult
from app.domains.assessment.entities.skill_result import SkillResult
from app.domains.assessment.events.assessment_completed import AssessmentCompleted
from app.domains.assessment.events.assessment_published import AssessmentPublished
from app.domains.assessment.events.assessment_scheduled import AssessmentScheduled
from app.domains.assessment.events.assessment_started import AssessmentStarted
from app.domains.assessment.events.student_failed import StudentFailed
from app.domains.assessment.events.student_passed import StudentPassed
from app.domains.assessment.exceptions.invalid_assessment_result import (
    InvalidAssessmentResultError,
)
from app.domains.assessment.exceptions.invalid_assessment_state import (
    InvalidAssessmentStateError,
)
from app.domains.assessment.value_objects.assessment_status import AssessmentStatus
from app.domains.assessment.value_objects.assessment_type import AssessmentType
from app.domains.assessment.value_objects.grade import Grade
from app.domains.assessment.value_objects.pass_fail import PassFail
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.shared.domain_event import DomainEvent


@dataclass(kw_only=True)
class Assessment(AggregateRoot[str]):
    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    assessment_type: str
    program_id: str
    level_id: str
    group_id: str | None = None
    unit_number: int | None = None
    status: str = AssessmentStatus.SCHEDULED
    scheduled_date: str | None = None
    completed_date: datetime | None = None
    published_date: datetime | None = None

    results: list[AssessmentResult] = field(default_factory=list)
    notes: list[AssessmentNote] = field(default_factory=list)

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    @staticmethod
    def create(
        assessment_type: str,
        program_id: str,
        level_id: str,
        student_ids: list[str],
        group_id: str | None = None,
        unit_number: int | None = None,
        scheduled_date: str | None = None,
        assessment_id: str | None = None,
    ) -> Assessment:
        if not AssessmentType.is_valid(assessment_type):
            raise InvalidAssessmentResultError(
                field="assessment_type",
                reason=f"Invalid assessment type: {assessment_type}",
            )
        if not program_id:
            raise InvalidAssessmentResultError(field="program_id", reason="Program ID is required")
        if not level_id:
            raise InvalidAssessmentResultError(field="level_id", reason="Level ID is required")
        if not student_ids:
            raise InvalidAssessmentResultError(
                field="student_ids", reason="At least one student must be assigned"
            )

        assessment = Assessment(
            id=assessment_id or str(uuid.uuid4()),
            assessment_type=assessment_type,
            program_id=program_id,
            level_id=level_id,
            group_id=group_id,
            unit_number=unit_number,
            scheduled_date=scheduled_date,
        )

        for student_id in student_ids:
            result = AssessmentResult(
                id=uuid.uuid4(),
                student_id=student_id,
            )
            assessment.results.append(result)

        assessment.record_event(
            AssessmentScheduled(
                aggregate_id=assessment.id,
                aggregate_type="Assessment",
                assessment_id=assessment.id,
                assessment_type=assessment_type,
                program_id=program_id,
                level_id=level_id,
                group_id=group_id,
                unit_number=unit_number,
                student_ids=tuple(student_ids),
                scheduled_date=scheduled_date,
            )
        )
        return assessment

    def start(self, started_by: str) -> None:
        if self.status != AssessmentStatus.SCHEDULED:
            raise InvalidAssessmentStateError(
                f"Cannot start assessment in state: {self.status}"
            )
        self._transition(
            target=AssessmentStatus.IN_PROGRESS,
            event_factory=lambda: AssessmentStarted(
                aggregate_id=self.id,
                aggregate_type="Assessment",
                assessment_id=self.id,
                started_by=started_by,
            ),
        )

    def record_result(
        self,
        student_id: str,
        score: Decimal,
        grade: Grade,
        recorded_by: str,
        teacher_comments: str | None = None,
        teacher_recommendation: str | None = None,
        skill_scores: list[tuple[str, Decimal, Grade, str | None]] | None = None,
    ) -> None:
        self._assert_not_terminal()
        result = self._find_result(student_id)
        result.record_score(
            score=score,
            grade=grade,
            recorded_by=recorded_by,
            teacher_comments=teacher_comments,
            teacher_recommendation=teacher_recommendation,
        )
        if skill_scores:
            for skill, sk_score, sk_grade, sk_comments in skill_scores:
                skill_result = SkillResult(
                    id=uuid.uuid4(),
                    skill=skill,
                    score=sk_score,
                    grade=sk_grade,
                    pass_fail=PassFail.pass_() if sk_grade.is_passing() else PassFail.fail(),
                    comments=sk_comments,
                )
                result.add_skill_result(skill_result)

    def complete(self, completed_by: str) -> None:
        self._assert_not_terminal()
        if self.status != AssessmentStatus.IN_PROGRESS:
            raise InvalidAssessmentStateError(
                f"Cannot complete assessment in state: {self.status}"
            )
        for result in self.results:
            if not result.has_score():
                raise InvalidAssessmentStateError(
                    f"Student {result.student_id} has no recorded result"
                )
        self.status = AssessmentStatus.COMPLETED
        self.completed_date = datetime.now()
        self._increment_version()
        self.record_event(
            AssessmentCompleted(
                aggregate_id=self.id,
                aggregate_type="Assessment",
                assessment_id=self.id,
                completed_by=completed_by,
                result_count=len(self.results),
            )
        )

    def publish(self, published_by: str) -> None:
        self._assert_not_terminal()
        if self.status != AssessmentStatus.COMPLETED:
            raise InvalidAssessmentStateError(
                f"Cannot publish assessment in state: {self.status}"
            )
        self.status = AssessmentStatus.PUBLISHED
        self.published_date = datetime.now()
        self._increment_version()

        pass_count = 0
        fail_count = 0
        for result in self.results:
            if result.pass_fail and result.pass_fail.is_pass():
                pass_count += 1
                self.record_event(
                    StudentPassed(
                        aggregate_id=self.id,
                        aggregate_type="Assessment",
                        assessment_id=self.id,
                        student_id=result.student_id,
                        grade=result.overall_grade.value if result.overall_grade else "",
                        score=result.overall_score or Decimal(0),
                    )
                )
            else:
                fail_count += 1
                self.record_event(
                    StudentFailed(
                        aggregate_id=self.id,
                        aggregate_type="Assessment",
                        assessment_id=self.id,
                        student_id=result.student_id,
                        grade=result.overall_grade.value if result.overall_grade else "",
                        score=result.overall_score or Decimal(0),
                    )
                )

        self.record_event(
            AssessmentPublished(
                aggregate_id=self.id,
                aggregate_type="Assessment",
                assessment_id=self.id,
                published_by=published_by,
                pass_count=pass_count,
                fail_count=fail_count,
                total_students=len(self.results),
            )
        )

    def reschedule(self) -> None:
        self._transition(
            target=AssessmentStatus.SCHEDULED,
            event_factory=lambda: AssessmentScheduled(
                aggregate_id=self.id,
                aggregate_type="Assessment",
                assessment_id=self.id,
                assessment_type=self.assessment_type,
                program_id=self.program_id,
                level_id=self.level_id,
                group_id=self.group_id,
                unit_number=self.unit_number,
                student_ids=tuple(r.student_id for r in self.results),
                scheduled_date=None,
            ),
        )

    def reopen(self, started_by: str) -> None:
        if self.status != AssessmentStatus.COMPLETED:
            raise InvalidAssessmentStateError(
                f"Cannot reopen assessment in state: {self.status}"
            )
        self._transition(
            target=AssessmentStatus.IN_PROGRESS,
            event_factory=lambda: AssessmentStarted(
                aggregate_id=self.id,
                aggregate_type="Assessment",
                assessment_id=self.id,
                started_by=started_by,
            ),
        )

    def add_note(self, author: str, content: str, category: str | None = None) -> None:
        note = AssessmentNote(
            id=uuid.uuid4(),
            author=author,
            content=content,
            category=category,
        )
        self.notes.append(note)

    def get_result(self, student_id: str) -> AssessmentResult | None:
        return self._find_result(student_id)

    def has_all_results(self) -> bool:
        return all(r.has_score() for r in self.results)

    def has_result(self, student_id: str) -> bool:
        result = self._find_result(student_id)
        return result is not None and result.has_score()

    def _find_result(self, student_id: str) -> AssessmentResult:
        for result in self.results:
            if result.student_id == student_id:
                return result
        raise InvalidAssessmentResultError(
            field="student_id", reason=f"Student {student_id} not found in assessment"
        )

    def _assert_not_terminal(self) -> None:
        if self.status in AssessmentStatus.terminal_statuses():
            raise InvalidAssessmentStateError(
                f"Cannot modify assessment in terminal state: {self.status}"
            )

    def _transition(
        self, target: str, event_factory: Callable[[], DomainEvent]
    ) -> None:
        self._assert_not_terminal()
        if not AssessmentStatus.can_transition_to(self.status, target):
            raise InvalidAssessmentStateError(
                f"Cannot transition from {self.status} to {target}"
            )
        self.status = target
        self._increment_version()
        self.record_event(event_factory())
