from __future__ import annotations

from datetime import UTC, datetime

from app.domains.attendance.entities.learning_session import LearningSession
from app.domains.attendance.identifiers import LearningSessionId


def row_to_learning_session(row) -> LearningSession:
    session = LearningSession(
        id=LearningSessionId(row["id"]),
        tenant_id=row["tenant_id"],
        group_id=row["group_id"],
        starts_at=row["starts_at"],
        duration_minutes=row["duration_minutes"],
        room=row["room"],
        lesson=row["lesson"],
        homework=row["homework"],
        notes=row["notes"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    # ConcurrencyToken (P4): restore BOTH the current version and the base
    # version the row was read at (BCMP-002/003/004 mapper precedent).
    session._version = row["version"]
    session._base_version = row["version"]
    return session


def learning_session_to_row(session: LearningSession, *, tenant_id: str) -> dict:
    """Aggregate → storage row. Zero-translation mapper (ADR-032 §10):
    ``tenant_id`` and ``school_id`` are both written from the aggregate's
    tenant (ADR-027 — school_id IS tenant_id; single writer ⇒ no drift)."""
    now = datetime.now(UTC)
    return {
        "id": str(session.id),
        "tenant_id": tenant_id,
        "school_id": tenant_id,
        "group_id": session.group_id,
        "starts_at": session.starts_at,
        "duration_minutes": session.duration_minutes,
        "room": session.room,
        "lesson": session.lesson,
        "homework": session.homework,
        "notes": session.notes,
        "created_at": session.created_at or now,
        "updated_at": session.updated_at or now,
        "version": session.version,
    }
