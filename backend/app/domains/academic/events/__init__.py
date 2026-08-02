from app.domains.academic.events.assessment_plan_assigned import AssessmentPlanAssigned
from app.domains.academic.events.book_package_assigned import BookPackageAssigned
from app.domains.academic.events.level_created import LevelCreated
from app.domains.academic.events.level_removed import LevelRemoved
from app.domains.academic.events.program_archived import ProgramArchived
from app.domains.academic.events.program_created import ProgramCreated
from app.domains.academic.events.program_restored import ProgramRestored

__all__ = [
    "AssessmentPlanAssigned",
    "BookPackageAssigned",
    "LevelCreated",
    "LevelRemoved",
    "ProgramArchived",
    "ProgramCreated",
    "ProgramRestored",
]
