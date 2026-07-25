from app.domains.teaching.events.curriculum_progress_updated import (
    CurriculumProgressUpdated,
)
from app.domains.teaching.events.homework_assigned import HomeworkAssigned
from app.domains.teaching.events.homework_completed import HomeworkCompleted
from app.domains.teaching.events.learning_outcome_achieved import (
    LearningOutcomeAchieved,
)
from app.domains.teaching.events.lesson_completed import LessonCompleted
from app.domains.teaching.events.level_completed import LevelCompleted
from app.domains.teaching.events.level_ready import LevelReady
from app.domains.teaching.events.level_started import LevelStarted
from app.domains.teaching.events.session_consumed import SessionConsumed
from app.domains.teaching.events.unit_completed import UnitCompleted
from app.domains.teaching.events.unit_completion_signaled import UnitCompletionSignaled
from app.domains.teaching.events.unit_started import UnitStarted

__all__ = [
    "CurriculumProgressUpdated",
    "HomeworkAssigned",
    "HomeworkCompleted",
    "LearningOutcomeAchieved",
    "LessonCompleted",
    "LevelCompleted",
    "LevelReady",
    "LevelStarted",
    "SessionConsumed",
    "UnitCompleted",
    "UnitCompletionSignaled",
    "UnitStarted",
]
