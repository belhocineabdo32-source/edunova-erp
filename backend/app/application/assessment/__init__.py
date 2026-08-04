"""Assessment application package (ADR-034).

Ratified application surface: 8 commands + 5 queries + handlers, all
tenant-scoped, reference-validated (parity 404), UoW-committed, events
published post-commit (ADR-034 §7/§10).
"""

from app.application.assessment.commands import (
    AddAssessmentNoteCommand,
    CompleteAssessmentCommand,
    CreateAssessmentCommand,
    PublishAssessmentCommand,
    RecordResultCommand,
    ReopenAssessmentCommand,
    RescheduleAssessmentCommand,
    StartAssessmentCommand,
)
from app.application.assessment.dtos import (
    AssessmentDTO,
    AssessmentNoteDTO,
    AssessmentResultDTO,
)
from app.application.assessment.handlers import (
    AddAssessmentNoteHandler,
    CompleteAssessmentHandler,
    CreateAssessmentHandler,
    GetAssessmentByIdHandler,
    ListAssessmentsByGroupHandler,
    ListAssessmentsByStatusHandler,
    ListAssessmentsByStudentHandler,
    ListAssessmentsHandler,
    PublishAssessmentHandler,
    RecordResultHandler,
    ReopenAssessmentHandler,
    RescheduleAssessmentHandler,
    StartAssessmentHandler,
)

__all__ = [
    "AddAssessmentNoteCommand",
    "AddAssessmentNoteHandler",
    "AssessmentDTO",
    "AssessmentNoteDTO",
    "AssessmentResultDTO",
    "CompleteAssessmentCommand",
    "CompleteAssessmentHandler",
    "CreateAssessmentCommand",
    "CreateAssessmentHandler",
    "GetAssessmentByIdHandler",
    "ListAssessmentsByGroupHandler",
    "ListAssessmentsByStatusHandler",
    "ListAssessmentsByStudentHandler",
    "ListAssessmentsHandler",
    "PublishAssessmentCommand",
    "PublishAssessmentHandler",
    "RecordResultCommand",
    "RecordResultHandler",
    "ReopenAssessmentCommand",
    "ReopenAssessmentHandler",
    "RescheduleAssessmentCommand",
    "RescheduleAssessmentHandler",
    "StartAssessmentCommand",
    "StartAssessmentHandler",
]