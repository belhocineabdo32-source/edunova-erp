from abc import ABC, abstractmethod

from app.domains.academic.entities.assessment_plan import AssessmentPlan
from app.domains.academic.entities.book_package import BookPackage
from app.domains.academic.entities.level import Level
from app.domains.academic.entities.program import Program
from app.domains.academic.value_objects.program_code import ProgramCode


class AcademicDomainService(ABC):
    @abstractmethod
    def create_program(self, code: ProgramCode, name: str) -> Program: ...

    @abstractmethod
    def archive_program(self, program_id: str) -> None: ...

    @abstractmethod
    def add_level_to_program(
        self, program_id: str, code: str, sequence_number: int, name: str
    ) -> Level: ...

    @abstractmethod
    def assign_book_package_to_level(
        self, level_id: str, package: BookPackage
    ) -> None: ...

    @abstractmethod
    def assign_assessment_plan_to_level(
        self, level_id: str, plan: AssessmentPlan
    ) -> None: ...

    @abstractmethod
    def get_program_with_levels(self, program_id: str) -> Program | None: ...
