from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.attendance.entities.learning_session import LearningSession
from app.domains.attendance.identifiers import LearningSessionId
from app.domains.shared.read_repository import IReadRepository


class LearningSessionRepository(
    IReadRepository[LearningSession, LearningSessionId], ABC
):
    """LearningSession repository contract (ADR-032 §4.3/§4.5/§5).
    Implementations must be tenant-scoped (P3), commit-free (UoW-owned),
    version-guarded (P4), and delete-guarded (ADR-032 §4.5: referenced by
    ``attendance_records.session_id`` → ConflictError → 409). Writes are
    capability only — the legacy surface has no session PUT/DELETE endpoints
    (none invented — OpenAPI stays 61)."""

    @abstractmethod
    def add(self, session: LearningSession) -> None: ...

    @abstractmethod
    def update(self, session: LearningSession) -> None: ...

    @abstractmethod
    def remove(self, session: LearningSession) -> None: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[LearningSession]: ...
