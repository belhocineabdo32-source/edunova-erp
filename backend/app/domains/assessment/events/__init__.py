from __future__ import annotations

from app.domains.assessment.events.assessment_completed import AssessmentCompleted
from app.domains.assessment.events.assessment_published import AssessmentPublished
from app.domains.assessment.events.assessment_scheduled import AssessmentScheduled
from app.domains.assessment.events.assessment_started import AssessmentStarted
from app.domains.assessment.events.student_failed import StudentFailed
from app.domains.assessment.events.student_passed import StudentPassed

__all__ = [
    "AssessmentCompleted",
    "AssessmentPublished",
    "AssessmentScheduled",
    "AssessmentStarted",
    "StudentFailed",
    "StudentPassed",
]
