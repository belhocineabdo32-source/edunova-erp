from app.domains.program.events.curriculum_created import CurriculumCreated
from app.domains.program.events.curriculum_deleted import CurriculumDeleted
from app.domains.program.events.curriculum_updated import CurriculumUpdated
from app.domains.program.events.level_created import LevelCreated
from app.domains.program.events.level_deleted import LevelDeleted
from app.domains.program.events.level_updated import LevelUpdated
from app.domains.program.events.program_created import ProgramCreated
from app.domains.program.events.program_deleted import ProgramDeleted
from app.domains.program.events.program_updated import ProgramUpdated
from app.domains.program.events.scope_created import ScopeCreated
from app.domains.program.events.scope_deleted import ScopeDeleted
from app.domains.program.events.scope_updated import ScopeUpdated

__all__ = [
    "CurriculumCreated",
    "CurriculumDeleted",
    "CurriculumUpdated",
    "LevelCreated",
    "LevelDeleted",
    "LevelUpdated",
    "ProgramCreated",
    "ProgramDeleted",
    "ProgramUpdated",
    "ScopeCreated",
    "ScopeDeleted",
    "ScopeUpdated",
]
