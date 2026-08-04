from __future__ import annotations

from enum import Enum


class AssessmentStatus(str, Enum):
    """Ratified Assessment lifecycle (ADR-034 §7) — the island's 4-state
    machine adopted verbatim: every transition is exercised by exactly one
    ratified command (StartAssessment / CompleteAssessment /
    PublishAssessment / RescheduleAssessment / ReopenAssessment) and no
    fabricated sub-workflow rides on it (the type/policy/retake machinery
    was rejected — R-3).

    SCHEDULED  — assessment created with a student roster (initial state)
    IN_PROGRESS — assessment is being executed (results recordable)
    COMPLETED  — execution finished; results complete
    PUBLISHED  — TERMINAL — results released; no outgoing transitions

    Rejected (never implemented): any assessment-type dimension, any
    additional state, any transition out of PUBLISHED (ADR-034 §7).
    """

    SCHEDULED = "SCHEDULED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    PUBLISHED = "PUBLISHED"

    @classmethod
    def _valid_transitions(cls) -> dict[str, frozenset[str]]:
        return {
            cls.SCHEDULED.value: frozenset({cls.IN_PROGRESS.value}),
            cls.IN_PROGRESS.value: frozenset(
                {cls.COMPLETED.value, cls.SCHEDULED.value}
            ),
            cls.COMPLETED.value: frozenset(
                {cls.PUBLISHED.value, cls.IN_PROGRESS.value}
            ),
            cls.PUBLISHED.value: frozenset(),
        }

    def can_transition_to(self, target: "AssessmentStatus") -> bool:
        return target.value in self._valid_transitions().get(self.value, frozenset())
