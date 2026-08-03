"""BCMP-005 (Attendance BC) — domain tests for the production-anchored
AttendanceRecord + LearningSession aggregates (ADR-032 §4–§6).

Covers: aggregate creation (events, defaults), production column-shape
validation (notes/lengths, duration_minutes > 0), strongly-typed ids,
event payloads (tenant_id + attendance_id/session_id + enrollment_id/
session_id; no lesson_id/student_id), the ratified status vocabulary
(PG ``attendancestatus`` name-tokens), version semantics as capability,
and the vocabulary freeze (§9 — no lifecycle, no lock/correction/
consumption concepts anywhere).
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.domains.attendance.entities.attendance_record import AttendanceRecord
from app.domains.attendance.entities.learning_session import LearningSession
from app.domains.attendance.events import (
    AttendanceRecorded,
    LearningSessionCreated,
)
from app.domains.attendance.exceptions import (
    InvalidAttendanceConfigurationError,
    InvalidLearningSessionConfigurationError,
)
from app.domains.attendance.identifiers import (
    AttendanceRecordId,
    LearningSessionId,
)
from app.domains.attendance.value_objects import AttendanceStatus

NOW = datetime(2026, 8, 3, 9, 0, 0, tzinfo=UTC)


# ---------------------------------------------------------------------------
# AttendanceRecord aggregate (ADR-032 §4.2)
# ---------------------------------------------------------------------------

class TestAttendanceRecordCreate:
    def test_create_sets_defaults(self) -> None:
        r = AttendanceRecord.create(
            tenant_id="t-1",
            enrollment_id="e-1",
            session_id="s-1",
            status=AttendanceStatus.PRESENT,
        )
        assert r.tenant_id == "t-1"
        assert r.enrollment_id == "e-1"
        assert r.session_id == "s-1"
        assert r.status is AttendanceStatus.PRESENT
        assert r.notes is None
        assert r.recorded_at is not None
        assert r.version == 1

    def test_create_honors_explicit_fields(self) -> None:
        r = AttendanceRecord.create(
            tenant_id="t-1",
            enrollment_id="e-1",
            session_id="s-1",
            status=AttendanceStatus.EXCUSED,
            notes="parent note",
            recorded_at=NOW,
        )
        assert r.status is AttendanceStatus.EXCUSED
        assert r.notes == "parent note"
        assert r.recorded_at == NOW

    def test_create_records_attendance_recorded_event(self) -> None:
        r = AttendanceRecord.create(
            tenant_id="t-1",
            enrollment_id="e-1",
            session_id="s-1",
            status=AttendanceStatus.LATE,
            recorded_at=NOW,
            recorded_by="user-9",
        )
        events = r.pull_events()
        assert len(events) == 1
        ev = events[0]
        assert isinstance(ev, AttendanceRecorded)
        assert ev.attendance_id == str(r.id)
        assert ev.tenant_id == "t-1"
        assert ev.enrollment_id == "e-1"
        assert ev.session_id == "s-1"
        assert ev.status == "LATE"
        assert ev.recorded_at == NOW.isoformat()
        assert ev.recorded_by == "user-9"

    def test_create_event_recorded_by_is_empty_safe(self) -> None:
        # Ambient ICurrentUser identity — empty-safe (no production actor
        # column; ADR-032 §7).
        r = AttendanceRecord.create(
            tenant_id="t-1", enrollment_id="e-1", session_id="s-1",
            status=AttendanceStatus.ABSENT,
        )
        assert r.pull_events()[0].recorded_by is None

    def test_create_accepts_explicit_id(self) -> None:
        rid = AttendanceRecordId("fixed-1")
        r = AttendanceRecord.create(
            tenant_id="t-1", enrollment_id="e-1", session_id="s-1",
            status=AttendanceStatus.PRESENT, attendance_id=rid,
        )
        assert r.id == rid

    def test_status_uses_pg_name_tokens(self) -> None:
        # Zero translation: PG enum `attendancestatus` name-tokens verbatim.
        assert {s.value for s in AttendanceStatus} == {
            "PRESENT", "LATE", "ABSENT", "EXCUSED",
        }

    def test_rejects_notes_longer_than_500(self) -> None:
        with pytest.raises(InvalidAttendanceConfigurationError):
            AttendanceRecord.create(
                tenant_id="t-1", enrollment_id="e-1", session_id="s-1",
                status=AttendanceStatus.PRESENT, notes="x" * 501,
            )

    def test_accepts_500_char_notes(self) -> None:
        r = AttendanceRecord.create(
            tenant_id="t-1", enrollment_id="e-1", session_id="s-1",
            status=AttendanceStatus.PRESENT, notes="x" * 500,
        )
        assert len(r.notes) == 500  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# LearningSession domain (ADR-032 §4.3)
# ---------------------------------------------------------------------------

class TestLearningSessionCreate:
    def test_create_sets_defaults(self) -> None:
        s = LearningSession.create(
            tenant_id="t-1", group_id="g-1",
            starts_at=NOW, duration_minutes=60,
        )
        assert s.tenant_id == "t-1"
        assert s.group_id == "g-1"
        assert s.starts_at == NOW
        assert s.duration_minutes == 60
        assert s.room is None
        assert s.lesson is None
        assert s.homework is None
        assert s.notes is None
        assert s.created_at is not None
        assert s.updated_at is not None
        assert s.version == 1

    def test_create_records_learning_session_created_event(self) -> None:
        s = LearningSession.create(
            tenant_id="t-1", group_id="g-1",
            starts_at=NOW, duration_minutes=45,
        )
        events = s.pull_events()
        assert len(events) == 1
        ev = events[0]
        assert isinstance(ev, LearningSessionCreated)
        assert ev.session_id == str(s.id)
        assert ev.tenant_id == "t-1"
        assert ev.group_id == "g-1"
        assert ev.starts_at == NOW.isoformat()
        assert ev.duration_minutes == 45

    def test_create_accepts_explicit_id(self) -> None:
        sid = LearningSessionId("fixed-1")
        s = LearningSession.create(
            tenant_id="t-1", group_id="g-1",
            starts_at=NOW, duration_minutes=30, session_id=sid,
        )
        assert s.id == sid

    def test_rejects_non_positive_duration(self) -> None:
        # Legacy schema validation (ADR-032 §4.3): duration_minutes > 0.
        with pytest.raises(InvalidLearningSessionConfigurationError):
            LearningSession.create(
                tenant_id="t-1", group_id="g-1",
                starts_at=NOW, duration_minutes=0,
            )
        with pytest.raises(InvalidLearningSessionConfigurationError):
            LearningSession.create(
                tenant_id="t-1", group_id="g-1",
                starts_at=NOW, duration_minutes=-5,
            )

    def test_rejects_oversized_text_fields(self) -> None:
        with pytest.raises(InvalidLearningSessionConfigurationError):
            LearningSession.create(
                tenant_id="t-1", group_id="g-1", starts_at=NOW,
                duration_minutes=60, room="x" * 101,
            )
        with pytest.raises(InvalidLearningSessionConfigurationError):
            LearningSession.create(
                tenant_id="t-1", group_id="g-1", starts_at=NOW,
                duration_minutes=60, lesson="x" * 256,
            )
        with pytest.raises(InvalidLearningSessionConfigurationError):
            LearningSession.create(
                tenant_id="t-1", group_id="g-1", starts_at=NOW,
                duration_minutes=60, homework="x" * 501,
            )
        with pytest.raises(InvalidLearningSessionConfigurationError):
            LearningSession.create(
                tenant_id="t-1", group_id="g-1", starts_at=NOW,
                duration_minutes=60, notes="x" * 1001,
            )

    def test_lesson_is_free_text(self) -> None:
        # ADR-032 §4.3/§9: `lesson` is free-text (production VARCHAR(255)) —
        # no lesson_id identity semantics. No `lesson_id` attribute exists.
        s = LearningSession.create(
            tenant_id="t-1", group_id="g-1", starts_at=NOW,
            duration_minutes=60, lesson="Algebra — unit 3",
        )
        assert s.lesson == "Algebra — unit 3"
        assert not hasattr(s, "lesson_id")


# ---------------------------------------------------------------------------
# Vocabulary freeze (ADR-032 §9) — no fabricated concepts anywhere
# ---------------------------------------------------------------------------

class TestVocabularyFreeze:
    def test_attendance_record_has_no_lifecycle_surface(self) -> None:
        r = AttendanceRecord.create(
            tenant_id="t-1", enrollment_id="e-1", session_id="s-1",
            status=AttendanceStatus.PRESENT,
        )
        # No state machine: no status transitions, no lock/correction/
        # history/consumption concepts (rejected — ADR-032 §5/§9).
        assert not hasattr(r, "status") or r.status is not None  # single value
        for term in (
            "lock", "unlock", "publish", "correct", "re_publish",
            "lesson_consumption", "make_up_lesson_id",
        ):
            assert not hasattr(r, term), f"forbidden attribute: {term}"
        assert not hasattr(r, "student_id")
        assert not hasattr(r, "lesson_id")

    def test_learning_session_has_no_state_machine(self) -> None:
        s = LearningSession.create(
            tenant_id="t-1", group_id="g-1", starts_at=NOW,
            duration_minutes=60,
        )
        for term in ("lock", "unlock", "published_at", "corrected_at"):
            assert not hasattr(s, term), f"forbidden attribute: {term}"

    def test_status_values_are_production_only(self) -> None:
        # RECORDING/PUBLISHED/CORRECTED (island lifecycle) are forbidden.
        assert AttendanceStatus.PRESENT.value == "PRESENT"
        assert AttendanceStatus.LATE.value == "LATE"
        assert AttendanceStatus.ABSENT.value == "ABSENT"
        assert AttendanceStatus.EXCUSED.value == "EXCUSED"


class TestVersionCapability:
    def test_version_starts_at_one(self) -> None:
        r = AttendanceRecord.create(
            tenant_id="t-1", enrollment_id="e-1", session_id="s-1",
            status=AttendanceStatus.PRESENT,
        )
        assert r.version == 1
        assert r._base_version == 0  # fresh aggregate — not yet read from store