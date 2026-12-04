"""AttendanceConsequence repository — I-003 Attendance → Enrollment.

Repository contract for AttendanceConsequence within the Enrollment BC.
Enforces tenant isolation (ID-008A F4 pattern).

This repository is Enrollment-owned. It does NOT query the Attendance BC.
"""

from abc import abstractmethod

from app.domains.enrollment.entities.attendance_consequence import (
    AttendanceConsequence,
)
from app.domains.shared.repository import Repository


class AttendanceConsequenceRepository(Repository["AttendanceConsequence"]):
    """Repository for AttendanceConsequence — I-003.

    Tenant-scoped. Every query is filtered by tenant_id.
    """

    @abstractmethod
    def add(self, consequence: AttendanceConsequence) -> None:
        """Persist a new attendance consequence."""
        ...

    @abstractmethod
    def get_by_attendance_id(
        self, attendance_id: str,
    ) -> AttendanceConsequence | None:
        """Return the consequence for the given attendance_id, or None.

        I-003: One consequence per attendance record.
        """
        ...

    @abstractmethod
    def update(self, consequence: AttendanceConsequence) -> None:
        """Update an existing attendance consequence."""
        ...

    @abstractmethod
    def list_by_enrollment(
        self, enrollment_id: str,
    ) -> list[AttendanceConsequence]:
        """List all consequences for an enrollment (for queries/reports)."""
        ...
