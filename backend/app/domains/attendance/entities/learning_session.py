from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.attendance.events.learning_session_created import (
    LearningSessionCreated,
)
from app.domains.attendance.exceptions import InvalidLearningSessionConfigurationError
from app.domains.attendance.identifiers import LearningSessionId
from app.domains.shared.aggregate_root import AggregateRoot

_ROOM_MAX_LENGTH = 100  # production `learning_sessions.room` VARCHAR(100)
_LESSON_MAX_LENGTH = 255  # production `learning_sessions.lesson` VARCHAR(255)
_HOMEWORK_MAX_LENGTH = 500  # production `learning_sessions.homework` VARCHAR(500)
_NOTES_MAX_LENGTH = 1000  # production `learning_sessions.notes` VARCHAR(1000)


@dataclass(kw_only=True)
class LearningSession(AggregateRoot[LearningSessionId]):
    """Production-anchored LearningSession aggregate (ADR-032 §4.3) — 1:1
    with the live ``learning_sessions`` table.

    Scheduling row only — no state machine (ADR-032 §5). ``group_id`` is FK
    identity to the Group BC (ADR-030 R-6 freeze — read-only reference).
    ``lesson`` is **free-text** (production VARCHAR(255)) — no ``lesson_id``
    identity semantics (vocabulary freeze §9; R-8: attendance anchors to
    ``learning_sessions``, NOT ``lessons``). ``starts_at`` is a datetime —
    NOT a date (island concept rejected).``"""

    tenant_id: str
    group_id: str
    starts_at: datetime
    duration_minutes: int
    room: str | None = None
    lesson: str | None = None
    homework: str | None = None
    notes: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        group_id: str,
        starts_at: datetime,
        duration_minutes: int,
        room: str | None = None,
        lesson: str | None = None,
        homework: str | None = None,
        notes: str | None = None,
        session_id: LearningSessionId | None = None,
    ) -> LearningSession:
        """Create a learning session (CreateLearningSession — legacy surface
        parity). ``duration_minutes > 0`` is legacy schema validation
        (ADR-032 §4.3). Group existence + same-tenant is enforced at the
        application layer (``_LearningSessionReferenceValidator``, legacy
        parity → 404)."""
        if duration_minutes <= 0:
            raise InvalidLearningSessionConfigurationError(
                "duration_minutes must be greater than 0"
            )
        if room is not None and len(room) > _ROOM_MAX_LENGTH:
            raise InvalidLearningSessionConfigurationError(
                f"room must be at most {_ROOM_MAX_LENGTH} characters"
            )
        if lesson is not None and len(lesson) > _LESSON_MAX_LENGTH:
            raise InvalidLearningSessionConfigurationError(
                f"lesson must be at most {_LESSON_MAX_LENGTH} characters"
            )
        if homework is not None and len(homework) > _HOMEWORK_MAX_LENGTH:
            raise InvalidLearningSessionConfigurationError(
                f"homework must be at most {_HOMEWORK_MAX_LENGTH} characters"
            )
        if notes is not None and len(notes) > _NOTES_MAX_LENGTH:
            raise InvalidLearningSessionConfigurationError(
                f"notes must be at most {_NOTES_MAX_LENGTH} characters"
            )
        now = datetime.now(UTC)
        session = LearningSession(
            id=session_id or LearningSessionId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            group_id=group_id,
            starts_at=starts_at,
            duration_minutes=duration_minutes,
            room=room,
            lesson=lesson,
            homework=homework,
            notes=notes,
            created_at=now,
            updated_at=now,
        )
        session.record_event(
            LearningSessionCreated(
                aggregate_id=str(session.id),
                aggregate_type="LearningSession",
                session_id=str(session.id),
                tenant_id=tenant_id,
                group_id=group_id,
                starts_at=starts_at.isoformat(),
                duration_minutes=duration_minutes,
            )
        )
        return session
