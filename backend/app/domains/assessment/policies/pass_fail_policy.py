from __future__ import annotations

from app.domains.assessment.value_objects.grade import Grade
from app.domains.assessment.value_objects.pass_fail_level import PassFailLevel


class PassFailPolicy:
    def determine_pass_fail(self, grade: Grade) -> PassFailLevel:
        if grade == Grade.A:
            return PassFailLevel.EXCELLENT
        if grade in {Grade.B, Grade.C}:
            return PassFailLevel.PASS
        if grade == Grade.D:
            return PassFailLevel.NEEDS_SUPPORT
        return PassFailLevel.FAIL
