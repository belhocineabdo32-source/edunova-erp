from __future__ import annotations

from abc import abstractmethod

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

    @abstractmethod
    def list_all(self) -> list[Lesson]: ...

    @abstractmethod
    def list_by_group(self, group_id: str) -> list[Lesson]: ...

    @abstractmethod
    def list_by_teacher(self, teacher_id: str) -> list[Lesson]: ...

    @abstractmethod
    def list_by_status(self, status: str) -> list[Lesson]: ...

    @abstractmethod
    def count_completed_in_level(
        self, program_code: str, level_code: str
    ) -> int: ...
