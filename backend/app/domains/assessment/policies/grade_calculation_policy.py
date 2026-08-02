from __future__ import annotations

from app.domains.assessment.value_objects.grade import Grade
from app.domains.assessment.value_objects.percent_score import PercentScore


class GradeCalculationPolicy:
    def calculate_grade(self, score: PercentScore) -> Grade:
        if score.value >= 90:
            return Grade.a()
        if score.value >= 75:
            return Grade.b()
        if score.value >= 60:
            return Grade.c()
        if score.value >= 40:
            return Grade.d()
        return Grade.f()
