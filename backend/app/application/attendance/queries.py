from __future__ import annotations

from dataclasses import dataclass

from app.application.query import Query


@dataclass(frozen=True)
class ListLearningSessionsQuery(Query):
    """Legacy surface parity (ADR-032 §5) — GET /sessions.

    Tenant-scoped list ordered ``starts_at`` desc (legacy
    ``LearningSessionRepository.list_by_school`` parity)."""

    tenant_id: str


@dataclass(frozen=True)
class ListEnrollmentAttendanceQuery(Query):
    """Legacy surface parity (ADR-032 §5) — GET /enrollments/{id}/attendance.

    Tenant ownership probe on the enrollment happens at the API layer (403)
    and in the handler (404 parity); the list itself is tenant-scoped."""

    tenant_id: str
    enrollment_id: str
