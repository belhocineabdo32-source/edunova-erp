from abc import ABC, abstractmethod

from app.domains.academic.entities.program import Program
from app.domains.academic.value_objects.program_code import ProgramCode


class ProgramRepository(ABC):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, program: Program) -> None: ...

    @abstractmethod
    def get_by_id(self, program_id: str) -> Program | None: ...

    @abstractmethod
    def get_by_code(self, code: ProgramCode) -> Program | None: ...

    @abstractmethod
    def exists_by_code(self, code: ProgramCode) -> bool: ...

    @abstractmethod
    def update(self, program: Program) -> None: ...
