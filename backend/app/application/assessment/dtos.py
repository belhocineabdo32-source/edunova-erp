from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True)
class SkillResultDTO:
    skill: str
    score: Decimal | None = None
    grade: str | None = None
    pass_fail: str | None = None
    comments: str | None = None


@dataclass(frozen=True)
class AssessmentResultDTO:
    student_id: str
    overall_score: Decimal | None = None
    overall_grade: str | None = None
    pass_fail: str | None = None
    teacher_recommendation: str | None = None
    teacher_comments: str | None = None
    recorded_by: str | None = None
    recorded_at: datetime | None = None
    skill_results: tuple[SkillResultDTO, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class NoteDTO:
    id: str
    author: str
    content: str
    category: str | None = None


@dataclass(frozen=True)
class AssessmentDTO:
    id: str
    assessment_type: str
    program_id: str
    level_id: str
    group_id: str | None = None
    unit_number: int | None = None
    status: str = "SCHEDULED"
    scheduled_date: str | None = None
    completed_date: datetime | None = None
    published_date: datetime | None = None
    version: int = 1
    results: tuple[AssessmentResultDTO, ...] = field(default_factory=tuple)
    notes: tuple[NoteDTO, ...] = field(default_factory=tuple)
