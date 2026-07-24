from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.academic.entities.program import Program
from app.domains.academic.value_objects.program_code import ProgramCode


class ProgramRepository(ABC):
    @abstractmethod
    def find_by_id(self, program_id: str) -> Program | None: ...

    @abstractmethod
    def find_by_code(self, school_id: str, code: ProgramCode) -> Program | None: ...

    @abstractmethod
    def find_by_school(self, school_id: str) -> list[Program]: ...

    @abstractmethod
    def save(self, program: Program) -> Program: ...

    @abstractmethod
    def delete(self, program: Program) -> None: ...
