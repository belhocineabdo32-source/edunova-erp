from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.academic.entities.level import Level
from app.domains.academic.entities.program import Program
from app.domains.academic.events.level_added import LevelAdded
from app.domains.academic.events.program_archived import ProgramArchived
from app.domains.academic.events.program_created import ProgramCreated
from app.domains.academic.value_objects.program_code import ProgramCode


class ProgramDomainService(ABC):
    @abstractmethod
    def create_program(
        self, school_id: str, code: ProgramCode, name: str
    ) -> tuple[Program, ProgramCreated]: ...

    @abstractmethod
    def add_level_to_program(
        self, program: Program, level: Level
    ) -> tuple[Program, LevelAdded]: ...

    @abstractmethod
    def archive_program(self, program: Program) -> tuple[Program, ProgramArchived]: ...

    @abstractmethod
    def validate_code_uniqueness(self, school_id: str, code: ProgramCode) -> None: ...

    @abstractmethod
    def validate_level_sequence(self, program: Program, level: Level) -> None: ...

    def ensure_code_is_unique(self, school_id: str, code: ProgramCode) -> None:
        self.validate_code_uniqueness(school_id, code)

    def ensure_valid_level_sequence(self, program: Program, level: Level) -> None:
        self.validate_level_sequence(program, level)
