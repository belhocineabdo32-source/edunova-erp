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
class ListLearningSessionsPageQuery(Query):
    """CAP-02 — ``GET /sessions``, resolved as one bounded SQL page.

    Same list as ``ListLearningSessionsQuery`` and the same order
    (``starts_at`` desc, legacy parity), bounded: ``limit``/``offset`` reach
    the database as ``LIMIT``/``OFFSET`` and describe no Python slice.

    Carries no filter and no scheduling notion — the route has none to pass
    (no recurrence, no room resource, no holiday calendar, no conflict
    detection). ``tenant_id`` stays a field because this domain's read port
    takes it explicitly; the API resolves it from the authenticated principal
    (``get_current_tenant``), never from client input.
    """

    tenant_id: str
    limit: int = 20
    offset: int = 0


@dataclass(frozen=True)
class ListEnrollmentAttendanceQuery(Query):
    """Legacy surface parity (ADR-032 §5) — GET /enrollments/{id}/attendance.

    Tenant ownership probe on the enrollment happens at the API layer (403)
    and in the handler (404 parity); the list itself is tenant-scoped."""

    tenant_id: str
    enrollment_id: str
