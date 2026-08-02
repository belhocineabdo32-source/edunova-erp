from __future__ import annotations


class LessonConsumptionDecision:
    CONSUMED = "CONSUMED"
    NOT_CONSUMED = "NOT_CONSUMED"

    @classmethod
    def valid_decisions(cls) -> set[str]:
        return {cls.CONSUMED, cls.NOT_CONSUMED}
