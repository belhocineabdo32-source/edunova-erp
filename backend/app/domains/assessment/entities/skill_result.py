from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from app.domains.assessment.value_objects.grade import Grade
from app.domains.assessment.value_objects.pass_fail import PassFail
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class SkillResult(Entity[UUID]):
    skill: str
    score: Decimal | None = None
    grade: Grade | None = None
    pass_fail: PassFail | None = None
    comments: str | None = None

    def record(self, score: Decimal, grade: Grade, comments: str | None = None) -> None:
        self.score = score
        self.grade = grade
        self.pass_fail = PassFail.pass_() if grade.is_passing() else PassFail.fail()
        self.comments = comments
