from dataclasses import dataclass
from uuid import UUID

from app.domains.academic.entities.assessment_plan import AssessmentPlan
from app.domains.academic.entities.book_package import BookPackage
from app.domains.academic.value_objects.level_code import LevelCode
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class Level(Entity[UUID]):
    program_id: str = ""
    code: LevelCode | None = None
    sequence_number: int = 0
    name: str = ""
    book_package: BookPackage | None = None
    assessment_plan: AssessmentPlan | None = None

    def assign_book_package(self, package: BookPackage) -> None:
        self.book_package = package

    def assign_assessment_plan(self, plan: AssessmentPlan) -> None:
        self.assessment_plan = plan
