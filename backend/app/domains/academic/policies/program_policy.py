from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.academic.entities.program import Program
from app.domains.academic.value_objects.program_code import ProgramCode


class ProgramPolicy(ABC):
    @abstractmethod
    def is_code_unique(
        self, school_id: str, code: ProgramCode, exclude_id: str | None = None
    ) -> bool: ...

    @abstractmethod
    def can_archive(self, program: Program) -> bool: ...

    @abstractmethod
    def ensure_code_format(self, code: ProgramCode) -> None: ...
