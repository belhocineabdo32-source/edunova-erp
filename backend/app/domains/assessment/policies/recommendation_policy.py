from __future__ import annotations

from app.domains.assessment.value_objects.grade import Grade
from app.domains.assessment.value_objects.pass_fail_level import PassFailLevel


class RecommendationPolicy:
    def determine_support_recommendation(
        self, grade: Grade, pass_fail: PassFailLevel
    ) -> str | None:
        if grade == Grade.F or pass_fail == PassFailLevel.FAIL:
            return "needs_support"
        if grade == Grade.D:
            return "needs_support"
        if grade in {Grade.A, Grade.B} and pass_fail == PassFailLevel.PASS:
            return "needs_enrichment"
        return None

    def determine_advancement_recommendation(
        self, pass_fail: PassFailLevel, grade: Grade
    ) -> str:
        if pass_fail == PassFailLevel.PASS and grade in {Grade.A, Grade.B, Grade.C}:
            return "ready_to_advance"
        if pass_fail == PassFailLevel.PASS and grade == Grade.D:
            return "needs_reinforcement"
        return "not_ready"
