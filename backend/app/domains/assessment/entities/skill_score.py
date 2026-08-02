from __future__ import annotations

from dataclasses import dataclass

from app.domains.assessment.value_objects.custom_rating import CustomRating
from app.domains.assessment.value_objects.grade import Grade
from app.domains.assessment.value_objects.percent_score import PercentScore
from app.domains.assessment.value_objects.skill_type import SkillType
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class SkillScore(Entity[str]):
    skill: SkillType
    score: PercentScore | None = None
    grade: Grade | None = None
    custom_rating: CustomRating | None = None
