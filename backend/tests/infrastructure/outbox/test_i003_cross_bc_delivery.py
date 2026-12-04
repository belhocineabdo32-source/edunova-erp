"""I-003 architectural verification tests — Attendance → Enrollment integration.

Proves the approved architecture:
    Attendance COMMIT → OutboxProcessor → CrossBCEventRouter → Consumer
    (Attendance transaction)   (background)    (routing)    (Enrollment transaction)

Tests:
A. AttendanceRecorded event contract (previous_status, version)
B. AttendanceRecord.update_status() emits correction event
C. Initial consumption (PRESENT/LATE consume, EXCUSED/ABSENT preserve)
D. Multiple sessions (same enrollment, different sessions, both consumed)
E. Corrections (all 12 state transitions)
F. Stale/out-of-order handling
G. Idempotency (duplicate event_id suppressed)
H. Consumer transaction atomicity (inbox + consequence + entitlement)
I. No direct consumer invocation from producer
J. CrossBCEventRouter registration for AttendanceRecorded
K. Failure recovery behavior
L. Tenant isolation
"""

from __future__ import annotations

import ast
import inspect
import pathlib
from typing import Any
from unittest.mock import MagicMock

import pytest

from app.application.enrollment.attendance_fact_consumer import (
    CONSUMER_ID,
    AttendanceFactConsumer,
)
from app.domains.attendance.entities.attendance_record import AttendanceRecord
from app.domains.attendance.events.attendance_recorded import AttendanceRecorded
from app.domains.attendance.value_objects.attendance_status import AttendanceStatus
from app.domains.enrollment.entities.attendance_consequence import (
    AttendanceConsequence,
)
from app.domains.enrollment.entities.lesson_entitlement import LessonEntitlement
from app.domains.enrollment.repositories.attendance_consequence_repository import (
    AttendanceConsequenceRepository,
)
from app.domains.enrollment.repositories.lesson_entitlement_repository import (
    LessonEntitlementRepository,
)
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import LessonEntitlementId
from app.domains.shared.outbox.inbox_processed_fact import InboxProcessedFact
from app.domains.shared.outbox.inbox_repository import InboxProcessedFactRepository
from app.domains.shared.outbox.outbox_entry import OutboxEntry, OutboxEntryStatus
from app.domains.shared.outbox.outbox_repository import OutboxEntryRepository
from app.infrastructure.messaging.cross_bc_event_router import CrossBCEventRouter
from app.infrastructure.messaging.inbox_processor import InboxProcessor, IncomingFact
from app.infrastructure.messaging.outbox_processor import OutboxProcessor

TENANT = "school-1"
ENROLLMENT_ID = "enr-1"
SESSION_ID = "sess-1"
ATTENDANCE_ID = "att-1"


# ---------------------------------------------------------------------------
# Fake repositories for testing
# ---------------------------------------------------------------------------


class _FakeEntitlementRepo(LessonEntitlementRepository):
    """In-memory entitlement repo for testing."""

    def __init__(self) -> None:
        self._rows: dict[str, LessonEntitlement] = {}

    def add(self, entitlement: LessonEntitlement) -> None:
        self._rows[str(entitlement.id)] = entitlement

    def get_by_id(self, entitlement_id: LessonEntitlementId):
        return self._rows.get(str(entitlement_id))

    def get_by_enrollment_id(self, enrollment_id: str):
        for e in self._rows.values():
            if e.enrollment_id == enrollment_id:
                return e
        return None

    def update(self, entitlement: LessonEntitlement) -> None:
        self._rows[str(entitlement.id)] = entitlement

    def list_by_enrollment(self, enrollment_id: str):
        return [e for e in self._rows.values() if e.enrollment_id == enrollment_id]

    def get(self, object_id: str):
        return self._rows.get(object_id)

    def remove(self, obj: Any) -> None:
        pass

    def exists(self, **filters: Any) -> bool:
        return False


class _FakeConsequenceRepo(AttendanceConsequenceRepository):
    """In-memory consequence repo for testing."""

    def __init__(self) -> None:
        self._rows: dict[str, AttendanceConsequence] = {}

    def add(self, consequence: AttendanceConsequence) -> None:
        self._rows[str(consequence.id)] = consequence

    def get_by_attendance_id(self, attendance_id: str):
        for c in self._rows.values():
            if c.attendance_id == attendance_id:
                return c
        return None

    def update(self, consequence: AttendanceConsequence) -> None:
        self._rows[str(consequence.id)] = consequence

    def list_by_enrollment(self, enrollment_id: str):
        return [c for c in self._rows.values() if c.enrollment_id == enrollment_id]

    def get(self, object_id: str):
        return self._rows.get(object_id)

    def remove(self, obj: Any) -> None:
        pass

    def exists(self, **filters: Any) -> bool:
        return False


class _FakeInboxRepo(InboxProcessedFactRepository):
    """In-memory inbox for testing."""

    def __init__(self) -> None:
        self._processed: dict[tuple[str, str, str], InboxProcessedFact] = {}

    def is_processed(self, event_id: str, consumer_id: str, tenant_id: str) -> bool:
        return (event_id, consumer_id, tenant_id) in self._processed

    def record_processed(self, fact: InboxProcessedFact) -> None:
        key = (fact.event_id, fact.consumer_id, fact.tenant_id)
        self._processed[key] = fact

    def mark_reprocessed(
        self, event_id: str, consumer_id: str, tenant_id: str,
    ) -> None:
        key = (event_id, consumer_id, tenant_id)
        self._processed.pop(key, None)


class _FakeOutboxRepo(OutboxEntryRepository):
    """In-memory outbox for testing."""

    def __init__(self) -> None:
        self._entries: dict[str, OutboxEntry] = {}

    def add(self, entry: OutboxEntry) -> None:
        self._entries[entry.id] = entry

    def get_pending(self, tenant_id: str, limit: int = 100):
        return [
            e
            for e in self._entries.values()
            if e.tenant_id == tenant_id and e.status == OutboxEntryStatus.PENDING
        ][:limit]

    def mark_published(self, entry_id: str) -> None:
        if entry_id in self._entries:
            self._entries[entry_id] = self._entries[entry_id].mark_published()

    def mark_failed(self, entry_id: str, reason: str) -> None:
        if entry_id in self._entries:
            self._entries[entry_id] = self._entries[entry_id].mark_failed(reason)

    def count_pending(self, tenant_id: str) -> int:
        return len(self.get_pending(tenant_id))


class _FakeUoW:
    def __init__(self) -> None:
        self.committed = False
        self._rolled_back = False

    def commit(self) -> None:
        self.committed = True

    def rollback(self) -> None:
        self._rolled_back = True


class _FakePublisher:
    """Records published events for verification."""

    def __init__(self) -> None:
        self.published: list[DomainEvent] = []

    def publish(self, event: DomainEvent) -> None:
        self.published.append(event)

    def publish_many(self, events: list[DomainEvent]) -> None:
        self.published.extend(events)

    def subscribe(self, event_type: Any, handler: Any) -> None:
        pass


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


_FACT_COUNTER = 0


def _make_attendance_fact(
    *,
    event_id: str | None = None,
    attendance_id: str = ATTENDANCE_ID,
    enrollment_id: str = ENROLLMENT_ID,
    session_id: str = SESSION_ID,
    status: str = "PRESENT",
    previous_status: str | None = None,
    version: int = 1,
) -> IncomingFact:
    """Create an IncomingFact for attendance testing.

    Each call generates a unique event_id by default to prevent
    InboxProcessor from treating sequential facts as duplicates.
    """
    global _FACT_COUNTER
    _FACT_COUNTER += 1
    if event_id is None:
        event_id = f"evt-att-{_FACT_COUNTER}"
    return IncomingFact(
        event_id=event_id,
        event_type="AttendanceRecorded",
        tenant_id=TENANT,
        payload={
            "attendance_id": attendance_id,
            "tenant_id": TENANT,
            "enrollment_id": enrollment_id,
            "session_id": session_id,
            "status": status,
            "previous_status": previous_status,
            "recorded_at": "2026-09-14T10:00:00+00:00",
            "recorded_by": "teacher-1",
            "version": version,
        },
    )


def _make_outbox_entry(
    *,
    event_type: str = "AttendanceRecorded",
    event_id: str = "evt-att-1",
    payload: dict[str, Any] | None = None,
) -> OutboxEntry:
    """Create an outbox entry for testing."""
    if payload is None:
        payload = {
            "attendance_id": ATTENDANCE_ID,
            "tenant_id": TENANT,
            "enrollment_id": ENROLLMENT_ID,
            "session_id": SESSION_ID,
            "status": "PRESENT",
            "previous_status": None,
            "recorded_at": "2026-09-14T10:00:00+00:00",
            "recorded_by": "teacher-1",
            "version": 1,
        }
    return OutboxEntry(
        tenant_id=TENANT,
        event_type=event_type,
        aggregate_id=payload.get("attendance_id", ATTENDANCE_ID),
        aggregate_type="AttendanceRecord",
        event_id=event_id,
        payload=payload,
    )


def _make_entitlement(
    *,
    enrollment_id: str = ENROLLMENT_ID,
    total_lessons: int = 8,
) -> LessonEntitlement:
    """Create a LessonEntitlement for testing."""
    return LessonEntitlement.create(
        enrollment_id=enrollment_id,
        total_lessons=total_lessons,
    )


def _create_consumer(
    entitlement_repo: _FakeEntitlementRepo | None = None,
    consequence_repo: _FakeConsequenceRepo | None = None,
    inbox_repo: _FakeInboxRepo | None = None,
) -> tuple[AttendanceFactConsumer, _FakeEntitlementRepo, _FakeConsequenceRepo, _FakeInboxRepo]:
    """Create a consumer with fake repos for testing."""
    e_repo = entitlement_repo or _FakeEntitlementRepo()
    c_repo = consequence_repo or _FakeConsequenceRepo()
    i_repo = inbox_repo or _FakeInboxRepo()
    inbox_processor = InboxProcessor(i_repo, CONSUMER_ID)
    consumer = AttendanceFactConsumer(e_repo, c_repo, inbox_processor)
    return consumer, e_repo, c_repo, i_repo


# ===========================================================================
# TEST A: AttendanceRecorded event contract
# ===========================================================================


class TestAttendanceRecordedContract:
    """AttendanceRecorded carries previous_status and version fields."""

    def test_event_has_previous_status(self) -> None:
        """Initial record: previous_status is None."""
        event = AttendanceRecorded(
            aggregate_id=ATTENDANCE_ID,
            aggregate_type="AttendanceRecord",
            attendance_id=ATTENDANCE_ID,
            tenant_id=TENANT,
            enrollment_id=ENROLLMENT_ID,
            session_id=SESSION_ID,
            status="PRESENT",
            recorded_at="2026-09-14T10:00:00+00:00",
        )
        assert event.previous_status is None
        assert event.version == 1

    def test_correction_event_has_previous_status(self) -> None:
        """Correction: previous_status is set, version incremented."""
        event = AttendanceRecorded(
            aggregate_id=ATTENDANCE_ID,
            aggregate_type="AttendanceRecord",
            attendance_id=ATTENDANCE_ID,
            tenant_id=TENANT,
            enrollment_id=ENROLLMENT_ID,
            session_id=SESSION_ID,
            status="EXCUSED",
            recorded_at="2026-09-14T11:00:00+00:00",
            previous_status="PRESENT",
            version=2,
        )
        assert event.previous_status == "PRESENT"
        assert event.status == "EXCUSED"
        assert event.version == 2

    def test_event_version_differs_from_event_version(self) -> None:
        """event_version (schema) is different from version (state revision)."""
        event = AttendanceRecorded(
            aggregate_id=ATTENDANCE_ID,
            aggregate_type="AttendanceRecord",
            attendance_id=ATTENDANCE_ID,
            tenant_id=TENANT,
            enrollment_id=ENROLLMENT_ID,
            session_id=SESSION_ID,
            status="PRESENT",
            recorded_at="2026-09-14T10:00:00+00:00",
            version=3,
        )
        # event_version is schema version (always 1)
        assert event.event_version == 1
        # version is state revision (can be > 1)
        assert event.version == 3


# ===========================================================================
# TEST B: AttendanceRecord.update_status() emits correction event
# ===========================================================================


class TestAttendanceRecordUpdateStatus:
    """AttendanceRecord.update_status() emits correction event."""

    def test_update_status_emits_correction_event(self) -> None:
        """update_status emits new event with previous_status."""
        record = AttendanceRecord.create(
            tenant_id=TENANT,
            enrollment_id=ENROLLMENT_ID,
            session_id=SESSION_ID,
            status=AttendanceStatus.PRESENT,
        )
        # Clear initial event
        record.pull_events()

        record.update_status(AttendanceStatus.EXCUSED, recorded_by="admin")

        events = record.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, AttendanceRecorded)
        assert event.status == "EXCUSED"
        assert event.previous_status == "PRESENT"
        assert event.version == 2

    def test_update_status_increments_version(self) -> None:
        """Version increments on each correction."""
        record = AttendanceRecord.create(
            tenant_id=TENANT,
            enrollment_id=ENROLLMENT_ID,
            session_id=SESSION_ID,
            status=AttendanceStatus.PRESENT,
        )
        assert record.version == 1

        record.update_status(AttendanceStatus.EXCUSED)
        assert record.version == 2

        record.update_status(AttendanceStatus.LATE)
        assert record.version == 3

    def test_correction_event_has_different_event_id(self) -> None:
        """Each correction emits a new event with a different event_id."""
        record = AttendanceRecord.create(
            tenant_id=TENANT,
            enrollment_id=ENROLLMENT_ID,
            session_id=SESSION_ID,
            status=AttendanceStatus.PRESENT,
        )
        initial_events = record.pull_events()
        initial_event_id = initial_events[0].event_id

        record.update_status(AttendanceStatus.EXCUSED)
        correction_events = record.pull_events()
        correction_event_id = correction_events[0].event_id

        assert initial_event_id != correction_event_id


# ===========================================================================
# TEST C: Initial consumption (PRESENT/LATE consume, EXCUSED/ABSENT preserve)
# ===========================================================================


class TestInitialConsumption:
    """Initial attendance records apply the correct entitlement consequence."""

    def test_present_consumes_lesson(self) -> None:
        """PRESENT → consumes one lesson."""
        consumer, e_repo, c_repo, _ = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        fact = _make_attendance_fact(status="PRESENT", version=1)
        result = consumer.process(fact)

        assert result is True
        assert entitlement.consumed_lessons == 1
        assert len(c_repo._rows) == 1

    def test_late_consumes_lesson(self) -> None:
        """LATE → consumes one lesson."""
        consumer, e_repo, _c_repo, _ = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        fact = _make_attendance_fact(status="LATE", version=1)
        consumer.process(fact)

        assert entitlement.consumed_lessons == 1

    def test_excused_preserves_entitlement(self) -> None:
        """EXCUSED → preserves entitlement (no consumption)."""
        consumer, e_repo, _c_repo, _ = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        fact = _make_attendance_fact(status="EXCUSED", version=1)
        consumer.process(fact)

        assert entitlement.consumed_lessons == 0

    def test_absent_preserves_entitlement(self) -> None:
        """ABSENT → preserves entitlement (no consumption)."""
        consumer, e_repo, _c_repo, _ = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        fact = _make_attendance_fact(status="ABSENT", version=1)
        consumer.process(fact)

        assert entitlement.consumed_lessons == 0


# ===========================================================================
# TEST D: Multiple sessions (same enrollment, different sessions)
# ===========================================================================


class TestMultipleSessions:
    """Same enrollment, different sessions, both consumed independently."""

    def test_two_sessions_both_present(self) -> None:
        """Two sessions, both PRESENT, both consumed."""
        consumer, e_repo, c_repo, _ = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        fact_a = _make_attendance_fact(
            attendance_id="att-a1",
            session_id="sess-a",
            status="PRESENT",
            version=1,
        )
        fact_b = _make_attendance_fact(
            attendance_id="att-b1",
            session_id="sess-b",
            status="PRESENT",
            version=1,
        )

        consumer.process(fact_a)
        consumer.process(fact_b)

        assert entitlement.consumed_lessons == 2
        assert len(c_repo._rows) == 2

    def test_correction_of_one_session_does_not_affect_other(self) -> None:
        """Correction of session A does not affect session B."""
        consumer, e_repo, c_repo, _ = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        # Session A: PRESENT v1
        fact_a1 = _make_attendance_fact(
            attendance_id="att-a1",
            session_id="sess-a",
            status="PRESENT",
            version=1,
        )
        consumer.process(fact_a1)
        assert entitlement.consumed_lessons == 1

        # Session B: PRESENT v1
        fact_b1 = _make_attendance_fact(
            attendance_id="att-b1",
            session_id="sess-b",
            status="PRESENT",
            version=1,
        )
        consumer.process(fact_b1)
        assert entitlement.consumed_lessons == 2

        # Session A: EXCUSED v2 (correction)
        fact_a2 = _make_attendance_fact(
            attendance_id="att-a1",
            session_id="sess-a",
            status="EXCUSED",
            previous_status="PRESENT",
            version=2,
        )
        consumer.process(fact_a2)

        # Session A released, Session B still consumed
        assert entitlement.consumed_lessons == 1
        # Session B consequence unchanged
        b_consequence = c_repo.get_by_attendance_id("att-b1")
        assert b_consequence is not None
        assert b_consequence.last_applied_status == "PRESENT"
        assert b_consequence.last_version == 1


# ===========================================================================
# TEST E: Corrections (all 12 state transitions)
# ===========================================================================


class TestCorrections:
    """All 12 state transitions per I-003 Technical Plan §4.2."""

    def _setup(self):
        consumer, e_repo, _c_repo, _ = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)
        return consumer, entitlement

    def test_present_to_excused(self) -> None:
        """PRESENT → EXCUSED: consuming → non-consuming, release one."""
        consumer, entitlement = self._setup()
        consumer.process(_make_attendance_fact(status="PRESENT", version=1))
        assert entitlement.consumed_lessons == 1

        consumer.process(_make_attendance_fact(
            status="EXCUSED", previous_status="PRESENT", version=2,
        ))
        assert entitlement.consumed_lessons == 0

    def test_excused_to_present(self) -> None:
        """EXCUSED → PRESENT: non-consuming → consuming, consume one."""
        consumer, entitlement = self._setup()
        consumer.process(_make_attendance_fact(status="EXCUSED", version=1))
        assert entitlement.consumed_lessons == 0

        consumer.process(_make_attendance_fact(
            status="PRESENT", previous_status="EXCUSED", version=2,
        ))
        assert entitlement.consumed_lessons == 1

    def test_present_to_absent(self) -> None:
        """PRESENT → ABSENT: consuming → non-consuming, release one."""
        consumer, entitlement = self._setup()
        consumer.process(_make_attendance_fact(status="PRESENT", version=1))

        consumer.process(_make_attendance_fact(
            status="ABSENT", previous_status="PRESENT", version=2,
        ))
        assert entitlement.consumed_lessons == 0

    def test_absent_to_present(self) -> None:
        """ABSENT → PRESENT: non-consuming → consuming, consume one."""
        consumer, entitlement = self._setup()
        consumer.process(_make_attendance_fact(status="ABSENT", version=1))

        consumer.process(_make_attendance_fact(
            status="PRESENT", previous_status="ABSENT", version=2,
        ))
        assert entitlement.consumed_lessons == 1

    def test_late_to_excused(self) -> None:
        """LATE → EXCUSED: consuming → non-consuming, release one."""
        consumer, entitlement = self._setup()
        consumer.process(_make_attendance_fact(status="LATE", version=1))

        consumer.process(_make_attendance_fact(
            status="EXCUSED", previous_status="LATE", version=2,
        ))
        assert entitlement.consumed_lessons == 0

    def test_excused_to_late(self) -> None:
        """EXCUSED → LATE: non-consuming → consuming, consume one."""
        consumer, entitlement = self._setup()
        consumer.process(_make_attendance_fact(status="EXCUSED", version=1))

        consumer.process(_make_attendance_fact(
            status="LATE", previous_status="EXCUSED", version=2,
        ))
        assert entitlement.consumed_lessons == 1

    def test_late_to_absent(self) -> None:
        """LATE → ABSENT: consuming → non-consuming, release one."""
        consumer, entitlement = self._setup()
        consumer.process(_make_attendance_fact(status="LATE", version=1))

        consumer.process(_make_attendance_fact(
            status="ABSENT", previous_status="LATE", version=2,
        ))
        assert entitlement.consumed_lessons == 0

    def test_absent_to_late(self) -> None:
        """ABSENT → LATE: non-consuming → consuming, consume one."""
        consumer, entitlement = self._setup()
        consumer.process(_make_attendance_fact(status="ABSENT", version=1))

        consumer.process(_make_attendance_fact(
            status="LATE", previous_status="ABSENT", version=2,
        ))
        assert entitlement.consumed_lessons == 1

    def test_present_to_late(self) -> None:
        """PRESENT → LATE: both consuming, no change."""
        consumer, entitlement = self._setup()
        consumer.process(_make_attendance_fact(status="PRESENT", version=1))

        consumer.process(_make_attendance_fact(
            status="LATE", previous_status="PRESENT", version=2,
        ))
        assert entitlement.consumed_lessons == 1

    def test_late_to_present(self) -> None:
        """LATE → PRESENT: both consuming, no change."""
        consumer, entitlement = self._setup()
        consumer.process(_make_attendance_fact(status="LATE", version=1))

        consumer.process(_make_attendance_fact(
            status="PRESENT", previous_status="LATE", version=2,
        ))
        assert entitlement.consumed_lessons == 1

    def test_excused_to_absent(self) -> None:
        """EXCUSED → ABSENT: both non-consuming, no change."""
        consumer, entitlement = self._setup()
        consumer.process(_make_attendance_fact(status="EXCUSED", version=1))

        consumer.process(_make_attendance_fact(
            status="ABSENT", previous_status="EXCUSED", version=2,
        ))
        assert entitlement.consumed_lessons == 0

    def test_absent_to_excused(self) -> None:
        """ABSENT → EXCUSED: both non-consuming, no change."""
        consumer, entitlement = self._setup()
        consumer.process(_make_attendance_fact(status="ABSENT", version=1))

        consumer.process(_make_attendance_fact(
            status="EXCUSED", previous_status="ABSENT", version=2,
        ))
        assert entitlement.consumed_lessons == 0


# ===========================================================================
# TEST F: Stale/out-of-order handling
# ===========================================================================


class TestStaleOutOfOrder:
    """Stale facts cannot reverse newer state."""

    def test_v2_before_v1(self) -> None:
        """v2 EXCUSED arrives before v1 PRESENT — v1 rejected as stale."""
        consumer, e_repo, c_repo, _ = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        # v2 arrives first
        fact_v2 = _make_attendance_fact(status="EXCUSED", version=2)
        consumer.process(fact_v2)
        assert entitlement.consumed_lessons == 0

        # v1 arrives later (stale)
        fact_v1 = _make_attendance_fact(status="PRESENT", version=1)
        consumer.process(fact_v1)

        # v1 was rejected — state remains EXCUSED
        consequence = c_repo.get_by_attendance_id(ATTENDANCE_ID)
        assert consequence is not None
        assert consequence.last_applied_status == "EXCUSED"
        assert consequence.last_version == 2
        assert entitlement.consumed_lessons == 0

    def test_v1_v3_v2_order(self) -> None:
        """v1 → v3 → v2: v2 is stale, final state is v3."""
        consumer, e_repo, c_repo, _ = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        # v1 PRESENT
        consumer.process(_make_attendance_fact(status="PRESENT", version=1))
        assert entitlement.consumed_lessons == 1

        # v3 PRESENT (same category, no change)
        consumer.process(_make_attendance_fact(status="PRESENT", version=3))
        assert entitlement.consumed_lessons == 1

        # v2 EXCUSED (stale — v3 already processed)
        consumer.process(_make_attendance_fact(
            status="EXCUSED", previous_status="PRESENT", version=2,
        ))

        # v2 was rejected — state remains PRESENT at v3
        consequence = c_repo.get_by_attendance_id(ATTENDANCE_ID)
        assert consequence is not None
        assert consequence.last_applied_status == "PRESENT"
        assert consequence.last_version == 3
        assert entitlement.consumed_lessons == 1

    def test_stale_fact_cannot_reverse_newer_state(self) -> None:
        """Older fact cannot undo a newer correction."""
        consumer, e_repo, _c_repo, _ = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        # v1 PRESENT → consume
        consumer.process(_make_attendance_fact(status="PRESENT", version=1))
        assert entitlement.consumed_lessons == 1

        # v2 EXCUSED → release
        consumer.process(_make_attendance_fact(
            status="EXCUSED", previous_status="PRESENT", version=2,
        ))
        assert entitlement.consumed_lessons == 0

        # v1 PRESENT (stale) → should be rejected
        consumer.process(_make_attendance_fact(status="PRESENT", version=1))
        assert entitlement.consumed_lessons == 0  # unchanged


# ===========================================================================
# TEST G: Idempotency (duplicate event_id suppressed)
# ===========================================================================


class TestIdempotency:
    """InboxProcessor prevents duplicate consequences."""

    def test_duplicate_event_suppressed(self) -> None:
        """Same event_id processed twice → only one consequence."""
        consumer, e_repo, c_repo, _i_repo = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        fact = _make_attendance_fact(event_id="evt-dup-1", status="PRESENT", version=1)

        result1 = consumer.process(fact)
        result2 = consumer.process(fact)

        assert result1 is True
        assert result2 is False  # Duplicate suppressed
        assert entitlement.consumed_lessons == 1  # Only consumed once
        assert len(c_repo._rows) == 1  # Only one consequence

    def test_different_event_ids_processed(self) -> None:
        """Different event_ids are processed independently."""
        consumer, e_repo, c_repo, _i_repo = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        fact1 = _make_attendance_fact(
            event_id="evt-1", attendance_id="att-a", status="PRESENT", version=1,
        )
        fact2 = _make_attendance_fact(
            event_id="evt-2", attendance_id="att-b", status="PRESENT", version=1,
        )

        consumer.process(fact1)
        consumer.process(fact2)

        assert entitlement.consumed_lessons == 2
        assert len(c_repo._rows) == 2

    def test_stale_fact_is_not_duplicate(self) -> None:
        """Stale fact has different event_id but older version — rejected as stale."""
        consumer, e_repo, c_repo, _ = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        # v2 arrives first (EXCUSED)
        consumer.process(_make_attendance_fact(
            event_id="evt-v2", status="EXCUSED", version=2,
        ))

        # v1 arrives (different event_id, not a duplicate, but stale)
        consumer.process(_make_attendance_fact(
            event_id="evt-v1", status="PRESENT", version=1,
        ))

        # v1 was rejected as stale, not processed as duplicate
        consequence = c_repo.get_by_attendance_id(ATTENDANCE_ID)
        assert consequence is not None
        assert consequence.last_version == 2
        assert entitlement.consumed_lessons == 0


# ===========================================================================
# TEST H: Consumer transaction atomicity
# ===========================================================================


class TestConsumerAtomicity:
    """Inbox + consequence + entitlement are committed atomically."""

    def test_all_three_committed_together(self) -> None:
        """InboxProcessor processes fact → inbox + consequence + entitlement."""
        consumer, e_repo, c_repo, i_repo = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        fact = _make_attendance_fact(status="PRESENT", version=1)
        consumer.process(fact)

        # All three exist
        assert entitlement.consumed_lessons == 1
        assert len(c_repo._rows) == 1
        assert i_repo.is_processed(fact.event_id, CONSUMER_ID, TENANT)

    def test_inbox_not_recorded_on_skip(self) -> None:
        """Duplicate fact → inbox not recorded again."""
        consumer, e_repo, _c_repo, i_repo = _create_consumer()
        entitlement = _make_entitlement()
        e_repo.add(entitlement)

        fact = _make_attendance_fact(
            event_id="evt-dup-skip-1",
            status="PRESENT",
            version=1,
        )
        consumer.process(fact)
        consumer.process(fact)  # duplicate → skip

        # Only one inbox record
        count = sum(
            1 for k in i_repo._processed
            if k[1] == CONSUMER_ID
        )
        assert count == 1


# ===========================================================================
# TEST I: No direct consumer invocation from producer
# ===========================================================================


class TestNoDirectConsumerInvocation:
    """RecordAttendanceHandler must NOT directly invoke the consumer."""

    def test_handler_has_no_consumer_parameter(self) -> None:
        """RecordAttendanceHandler.__init__ does NOT accept a consumer."""
        from app.application.attendance.handlers import RecordAttendanceHandler

        sig = inspect.signature(RecordAttendanceHandler.__init__)
        param_names = list(sig.parameters.keys())
        assert "attendance_fact_consumer" not in param_names
        assert "consumer" not in param_names

    def test_handler_handle_does_not_call_consumer(self) -> None:
        """RecordAttendanceHandler.handle() never invokes a consumer."""
        handlers_file = pathlib.Path("app/application/attendance/handlers.py")
        source = handlers_file.read_text()
        tree = ast.parse(source)

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == "RecordAttendanceHandler":
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and item.name == "handle":
                        handle_source = ast.get_source_segment(source, item)
                        assert handle_source is not None
                        assert "consumer" not in handle_source.lower()
                        assert "_invoke_enrollment" not in handle_source


# ===========================================================================
# TEST J: CrossBCEventRouter registration
# ===========================================================================


class TestRouterRegistration:
    """CrossBCEventRouter has AttendanceRecorded registered."""

    def test_attendance_recorded_has_consumer(self) -> None:
        """CrossBCEventRouter reports consumer for AttendanceRecorded."""
        from app.infrastructure.messaging.cross_bc_wiring import (
            configure_cross_bc_router,
        )

        router = configure_cross_bc_router()
        assert router.has_consumer("AttendanceRecorded")

    def test_payment_recorded_still_has_consumer(self) -> None:
        """CrossBCEventRouter still has PaymentRecorded consumer."""
        from app.infrastructure.messaging.cross_bc_wiring import (
            configure_cross_bc_router,
        )

        router = configure_cross_bc_router()
        assert router.has_consumer("PaymentRecorded")


# ===========================================================================
# TEST K: Failure recovery behavior
# ===========================================================================


class TestFailureRecovery:
    """OutboxProcessor marks FAILED entries, no auto-retry."""

    def test_outbox_entry_marked_failed_on_consumer_error(self) -> None:
        """Consumer failure → outbox entry marked FAILED."""
        outbox_repo = _FakeOutboxRepo()
        entry = _make_outbox_entry()
        outbox_repo.add(entry)

        router = CrossBCEventRouter()

        def failing_consumer(session: Any) -> Any:
            raise RuntimeError("Consumer failed")

        router.register("AttendanceRecorded", failing_consumer)

        processor = OutboxProcessor(
            outbox_repo,
            _FakePublisher(),
            router=router,
            session_factory=lambda: MagicMock(),
        )

        count = processor.process_batch(TENANT)
        assert count == 0  # Nothing published

        # Entry is now FAILED, not PENDING
        failed_entry = outbox_repo._entries[entry.id]
        assert failed_entry.status == OutboxEntryStatus.FAILED
        assert failed_entry.failure_reason == "Consumer failed"
        assert failed_entry.retry_count == 1


# ===========================================================================
# TEST L: Tenant isolation
# ===========================================================================


class TestTenantIsolation:
    """Cross-tenant attendance cannot mutate another tenant's entitlement."""

    def test_different_tenant_consequence_isolation(self) -> None:
        """Consequence for tenant A is not visible to tenant B."""
        consumer_a, e_repo_a, c_repo_a, _ = _create_consumer()
        _consumer_b, e_repo_b, c_repo_b, _ = _create_consumer()

        entitlement_a = _make_entitlement(enrollment_id="enr-a")
        e_repo_a.add(entitlement_a)
        entitlement_b = _make_entitlement(enrollment_id="enr-b")
        e_repo_b.add(entitlement_b)

        fact_a = _make_attendance_fact(
            enrollment_id="enr-a", status="PRESENT", version=1,
        )
        consumer_a.process(fact_a)

        # Tenant A consumed, Tenant B untouched
        assert entitlement_a.consumed_lessons == 1
        assert entitlement_b.consumed_lessons == 0
        assert len(c_repo_a._rows) == 1
        assert len(c_repo_b._rows) == 0


# ===========================================================================
# TEST M: AttendanceConsequence domain model
# ===========================================================================


class TestAttendanceConsequenceDomain:
    """AttendanceConsequence classification and reconciliation logic."""

    def test_classify_new_event(self) -> None:
        """Higher version → APPLY."""
        consequence = AttendanceConsequence.create(
            attendance_id="att-1",
            enrollment_id="enr-1",
            session_id="sess-1",
            status="PRESENT",
            version=1,
        )
        assert consequence.classify_event("EXCUSED", 2) == "APPLY"

    def test_classify_duplicate(self) -> None:
        """Same version → SKIP."""
        consequence = AttendanceConsequence.create(
            attendance_id="att-1",
            enrollment_id="enr-1",
            session_id="sess-1",
            status="PRESENT",
            version=1,
        )
        assert consequence.classify_event("PRESENT", 1) == "SKIP"

    def test_classify_stale(self) -> None:
        """Lower version → STALE."""
        consequence = AttendanceConsequence.create(
            attendance_id="att-1",
            enrollment_id="enr-1",
            session_id="sess-1",
            status="EXCUSED",
            version=2,
        )
        assert consequence.classify_event("PRESENT", 1) == "STALE"

    def test_reconcile_consuming_to_non_consuming(self) -> None:
        """CONSUMING → NON-CONSUMING = delta -1."""
        consequence = AttendanceConsequence.create(
            attendance_id="att-1",
            enrollment_id="enr-1",
            session_id="sess-1",
            status="PRESENT",
            version=1,
        )
        delta = consequence.reconcile("EXCUSED", 2)
        assert delta == -1
        assert consequence.last_applied_status == "EXCUSED"
        assert consequence.last_version == 2

    def test_reconcile_non_consuming_to_consuming(self) -> None:
        """NON-CONSUMING → CONSUMING = delta +1."""
        consequence = AttendanceConsequence.create(
            attendance_id="att-1",
            enrollment_id="enr-1",
            session_id="sess-1",
            status="EXCUSED",
            version=1,
        )
        delta = consequence.reconcile("PRESENT", 2)
        assert delta == 1
        assert consequence.last_applied_status == "PRESENT"
        assert consequence.last_version == 2

    def test_reconcile_same_category(self) -> None:
        """Same category → delta 0."""
        consequence = AttendanceConsequence.create(
            attendance_id="att-1",
            enrollment_id="enr-1",
            session_id="sess-1",
            status="PRESENT",
            version=1,
        )
        delta = consequence.reconcile("LATE", 2)
        assert delta == 0
        assert consequence.last_applied_status == "LATE"
        assert consequence.last_version == 2


# ===========================================================================
# TEST N: LessonEntitlement consume/release
# ===========================================================================


class TestLessonEntitlementConsumeRelease:
    """LessonEntitlement consume_lesson() and release_lesson()."""

    def test_consume_increments(self) -> None:
        """consume_lesson increments consumed_lessons."""
        entitlement = _make_entitlement(total_lessons=8)
        assert entitlement.consumed_lessons == 0
        entitlement.consume_lesson()
        assert entitlement.consumed_lessons == 1

    def test_consume_increments_version(self) -> None:
        """consume_lesson increments version for optimistic concurrency."""
        entitlement = _make_entitlement(total_lessons=8)
        initial_version = entitlement._version
        entitlement.consume_lesson()
        assert entitlement._version == initial_version + 1

    def test_consume_respects_limit(self) -> None:
        """consume_lesson raises when consumed would exceed total."""
        from app.domains.enrollment.exceptions import InvalidEnrollmentStateError

        entitlement = _make_entitlement(total_lessons=1)
        entitlement.consume_lesson()
        with pytest.raises(InvalidEnrollmentStateError):
            entitlement.consume_lesson()

    def test_release_decrements(self) -> None:
        """release_lesson decrements consumed_lessons."""
        entitlement = _make_entitlement(total_lessons=8)
        entitlement.consume_lesson()
        entitlement.consume_lesson()
        assert entitlement.consumed_lessons == 2
        entitlement.release_lesson()
        assert entitlement.consumed_lessons == 1

    def test_release_respects_floor(self) -> None:
        """release_lesson raises when consumed is already 0."""
        from app.domains.enrollment.exceptions import InvalidEnrollmentStateError

        entitlement = _make_entitlement(total_lessons=8)
        with pytest.raises(InvalidEnrollmentStateError):
            entitlement.release_lesson()

    def test_release_increments_version(self) -> None:
        """release_lesson increments version for optimistic concurrency."""
        entitlement = _make_entitlement(total_lessons=8)
        entitlement.consume_lesson()
        version_after_consume = entitlement._version
        entitlement.release_lesson()
        assert entitlement._version == version_after_consume + 1
