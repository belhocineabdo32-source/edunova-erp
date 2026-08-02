from __future__ import annotations

from decimal import Decimal

from app.application.command import Command


class CreateAssessmentCommand(Command):
    def __init__(
        self,
        assessment_type: str,
        program_id: str,
        level_id: str,
        student_ids: list[str],
        group_id: str | None = None,
        unit_number: int | None = None,
        scheduled_date: str | None = None,
        assessment_id: str | None = None,
    ) -> None:
        super().__init__()
        self.assessment_type = assessment_type
        self.program_id = program_id
        self.level_id = level_id
        self.student_ids = student_ids
        self.group_id = group_id
        self.unit_number = unit_number
        self.scheduled_date = scheduled_date
        self.assessment_id = assessment_id


class StartAssessmentCommand(Command):
    def __init__(self, assessment_id: str, started_by: str) -> None:
        super().__init__()
        self.assessment_id = assessment_id
        self.started_by = started_by


class RecordResultCommand(Command):
    def __init__(
        self,
        assessment_id: str,
        student_id: str,
        score: Decimal,
        grade: str,
        recorded_by: str,
        teacher_comments: str | None = None,
        teacher_recommendation: str | None = None,
        skill_scores: list[dict] | None = None,
    ) -> None:
        super().__init__()
        self.assessment_id = assessment_id
        self.student_id = student_id
        self.score = score
        self.grade = grade
        self.recorded_by = recorded_by
        self.teacher_comments = teacher_comments
        self.teacher_recommendation = teacher_recommendation
        self.skill_scores = skill_scores


class CompleteAssessmentCommand(Command):
    def __init__(self, assessment_id: str, completed_by: str) -> None:
        super().__init__()
        self.assessment_id = assessment_id
        self.completed_by = completed_by


class PublishAssessmentCommand(Command):
    def __init__(self, assessment_id: str, published_by: str) -> None:
        super().__init__()
        self.assessment_id = assessment_id
        self.published_by = published_by


class RescheduleAssessmentCommand(Command):
    def __init__(self, assessment_id: str) -> None:
        super().__init__()
        self.assessment_id = assessment_id


class ReopenAssessmentCommand(Command):
    def __init__(self, assessment_id: str, started_by: str) -> None:
        super().__init__()
        self.assessment_id = assessment_id
        self.started_by = started_by


class AddNoteCommand(Command):
    def __init__(
        self,
        assessment_id: str,
        author: str,
        content: str,
        category: str | None = None,
    ) -> None:
        super().__init__()
        self.assessment_id = assessment_id
        self.author = author
        self.content = content
        self.category = category
