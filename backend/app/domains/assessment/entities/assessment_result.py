from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from app.domains.assessment.entities.skill_result import SkillResult
from app.domains.assessment.value_objects.grade import Grade
from app.domains.assessment.value_objects.pass_fail import PassFail
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class AssessmentResult(Entity[UUID]):
    student_id: str
    overall_score: Decimal | None = None
    overall_grade: Grade | None = None
    pass_fail: PassFail | None = None
    teacher_recommendation: str | None = None
    teacher_comments: str | None = None
    recorded_by: str | None = None
    recorded_at: datetime | None = None
    skill_results: list[SkillResult] = field(default_factory=list)

    def record_score(
        self,
        score: Decimal,
        grade: Grade,
        recorded_by: str,
        teacher_comments: str | None = None,
        teacher_recommendation: str | None = None,
    ) -> None:
        self.overall_score = score
        self.overall_grade = grade
        self.pass_fail = PassFail.pass_() if grade.is_passing() else PassFail.fail()
        self.recorded_by = recorded_by
        self.recorded_at = datetime.now()
        self.teacher_comments = teacher_comments
        self.teacher_recommendation = teacher_recommendation

    def add_skill_result(self, skill_result: SkillResult) -> None:
        existing = [sr for sr in self.skill_results if sr.skill == skill_result.skill]
        if existing:
            existing[0].score = skill_result.score
            existing[0].grade = skill_result.grade
            existing[0].pass_fail = skill_result.pass_fail
            existing[0].comments = skill_result.comments
        else:
            self.skill_results.append(skill_result)

    def has_score(self) -> bool:
        return self.overall_score is not None and self.overall_grade is not None


