from __future__ import annotations

from abc import abstractmethod

from app.domains.attendance.entities.session_attendance import SessionAttendance
from app.domains.shared.read_repository import IReadRepository
from app.domains.shared.repository import Repository


class AttendanceRepository(
    Repository["SessionAttendance"], IReadRepository[SessionAttendance, str]
):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, session: SessionAttendance) -> None: ...

    @abstractmethod
    def get_by_id(self, session_id: str) -> SessionAttendance | None: ...

    @abstractmethod
    def exists_by_id(self, id: str) -> bool: ...

    @abstractmethod
    def update(self, session: SessionAttendance) -> None: ...

    @abstractmethod
    def list_all(self) -> list[SessionAttendance]: ...

    @abstractmethod
    def list_by_group(self, group_id: str) -> list[SessionAttendance]: ...

    @abstractmethod
    def list_by_status(self, status: str) -> list[SessionAttendance]: ...

    @abstractmethod
    def list_by_lesson(self, lesson_id: str) -> list[SessionAttendance]: ...

    @abstractmethod
    def exists(self, **filters: object) -> bool: ...

    @abstractmethod
    def remove(self, session: SessionAttendance) -> None: ...
