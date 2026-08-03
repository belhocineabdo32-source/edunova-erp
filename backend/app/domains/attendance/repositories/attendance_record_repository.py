from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.attendance.entities.attendance_record import AttendanceRecord
from app.domains.attendance.identifiers import AttendanceRecordId
from app.domains.shared.read_repository import IReadRepository


class AttendanceRecordRepository(
    IReadRepository[AttendanceRecord, AttendanceRecordId], ABC
):
    """AttendanceRecord repository contract (ADR-032 §4.2/§4.5/§5).
    Implementations must be tenant-scoped (P3), commit-free (UoW-owned),
    version-guarded (P4), and delete-safe (leaf — empty reference
    inventory). Writes are capability only — the legacy surface has no
    attendance PUT/DELETE endpoints (none invented — OpenAPI stays 61)."""

    @abstractmethod
    def add(self, record: AttendanceRecord) -> None: ...

    @abstractmethod
    def update(self, record: AttendanceRecord) -> None: ...

    @abstractmethod
    def remove(self, record: AttendanceRecord) -> None: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[AttendanceRecord]: ...

    @abstractmethod
    def list_by_enrollment(
        self, tenant_id: str, enrollment_id: str
    ) -> list[AttendanceRecord]: ...

    @abstractmethod
    def get_by_enrollment_session(
        self, tenant_id: str, enrollment_id: str, session_id: str
    ) -> AttendanceRecord | None: ...
