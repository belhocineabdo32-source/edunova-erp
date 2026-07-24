from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.academic.entities.program import Program


class ProgramService(ABC):
    @abstractmethod
    def create_program(self, program: Program) -> Program: ...

    @abstractmethod
    def update_program(self, program: Program) -> Program: ...

    @abstractmethod
    def archive_program(self, program_id: str) -> None: ...
