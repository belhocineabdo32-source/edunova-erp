from __future__ import annotations

from abc import abstractmethod
from datetime import date

from app.domains.shared.read_repository import IReadRepository
from app.domains.shared.repository import Repository
from app.domains.teaching.entities.lesson import Lesson


class LessonRepository(Repository["Lesson"], IReadRepository[Lesson, str]):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, lesson: Lesson) -> None: ...

    @abstractmethod
    def get_by_id(self, lesson_id: str) -> Lesson | None: ...

    @abstractmethod
    def exists_by_id(self, id: str) -> bool: ...

    @abstractmethod
    def update(self, lesson: Lesson) -> None: ...

    # ACT-09 (S-6): ``date_from``/``date_to`` are OPTIONAL calendar-date
    # bounds, INCLUSIVE at both ends, applied in SQL against the lesson date.
    # Omitting both preserves the previous unfiltered contract exactly. A
    # lesson with no date is never inside a bounded range.

    @abstractmethod
    def list_all(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Lesson]: ...

    @abstractmethod
    def list_by_group(
        self,
        group_id: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Lesson]: ...

    @abstractmethod
    def list_by_teacher(
        self,
        teacher_id: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Lesson]: ...

    @abstractmethod
    def list_by_status(
        self,
        status: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Lesson]: ...

    @abstractmethod
    def count_completed_in_level(
        self, program_code: str, level_code: str
    ) -> int: ...
