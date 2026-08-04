"""Assessment domain package (ADR-034).

Production-aligned Assessment catalog — Assessment aggregate +
AssessmentResult child + AssessmentNote leaf. Ratified lifecycle
SCHEDULED → IN_PROGRESS → COMPLETED → PUBLISHED; 6 events v1; tenant-
by-construction (ADR-027); FK identity references only (R-2).

Rejected island concepts (R-3) are intentionally absent: no assessment
types, no unit_number, no skill machinery, no policies, no
recommendation/placement/retake/certificate/graduation vocabulary.
"""

from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.entities.assessment_note import AssessmentNote
from app.domains.assessment.entities.assessment_result import AssessmentResult
from app.domains.assessment.identifiers import (
    AssessmentId,
    AssessmentNoteId,
    AssessmentResultId,
)

__all__ = [
    "Assessment",
    "AssessmentId",
    "AssessmentNote",
    "AssessmentNoteId",
    "AssessmentResult",
    "AssessmentResultId",
]
