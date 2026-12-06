"""OutboxWorker tests — operational drain with deferred S6 types.

The worker must:
  * drain non-deferred facts so FAILED/PENDING are meaningful
  * leave PaymentRecorded / AttendanceRecorded PENDING (owner decision)
  * discover tenants from the outbox table itself
  * surface per-entry failures without crashing the pass
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.application.event_publisher import EventPublisher
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.outbox.outbox_entry import OutboxEntry
from app.infrastructure.messaging.outbox_worker import (
    DEFERRED_EVENT_TYPES,
    OutboxWorker,
)
from app.infrastructure.persistence.outbox.outbox_repository import (
    SqlAlchemyOutboxEntryRepository,
)
from app.infrastructure.persistence.outbox.outbox_tables import outbox_entries_table
from tests.database import TestingSessionLocal


class RecordingPublisher(EventPublisher):
    def __init__(self) -> None:
        self.published: list[DomainEvent] = []

    def publish(self, event: DomainEvent) -> None:
        self.published.append(event)

    def publish_many(self, events: list[DomainEvent]) -> None:
        self.published.extend(events)

    def subscribe(
        self,
        event_type: type[DomainEvent],
        handler: Callable[[DomainEvent], None],
    ) -> None:
        pass


class FailingPublisher(EventPublisher):
    def publish(self, event: DomainEvent) -> None:
        raise RuntimeError("publisher unavailable")

    def publish_many(self, events: list[DomainEvent]) -> None:
        raise RuntimeError("publisher unavailable")

    def subscribe(
        self,
        event_type: type[DomainEvent],
        handler: Callable[[DomainEvent], None],
    ) -> None:
        pass


def _entry(
    tenant_id: str,
    event_type: str,
    *,
    event_id: str | None = None,
    created_at: datetime | None = None,
) -> OutboxEntry:
    return OutboxEntry(
        tenant_id=tenant_id,
        event_type=event_type,
        aggregate_id="aggregate-1",
        aggregate_type="Invoice",
        event_id=event_id or f"event-{tenant_id}-{event_type}",
        payload={"probe": True},
        occurred_at=datetime.now(timezone.utc),
        created_at=created_at or datetime.now(timezone.utc),
    )


def _seed(entries: list[OutboxEntry]) -> None:
    session = TestingSessionLocal()
    try:
        for entry in entries:
            repo = SqlAlchemyOutboxEntryRepository(session, entry.tenant_id)
            repo.add(entry)
        session.commit()
    finally:
        session.close()


def _status(event_id: str) -> str:
    session = TestingSessionLocal()
    try:
        return session.execute(
            select(outbox_entries_table.c.status).where(
                outbox_entries_table.c.event_id == event_id
            )
        ).scalar_one()
    finally:
        session.close()


def test_worker_publishes_non_deferred_and_keeps_s6_pending(db):
    _seed(
        [
            _entry("tenant-a", "InvoiceSettled"),
            _entry("tenant-a", "PaymentRecorded"),
            _entry("tenant-a", "AttendanceRecorded"),
        ]
    )

    result = OutboxWorker(TestingSessionLocal).run_once()

    assert result.tenants == 1
    assert result.published == 1
    assert result.deferred_pending == 2
    assert result.failed == 0
    assert result.errors == 0
    assert result.healthy

    assert _status("event-tenant-a-InvoiceSettled") == "PUBLISHED"
    assert _status("event-tenant-a-PaymentRecorded") == "PENDING"
    assert _status("event-tenant-a-AttendanceRecorded") == "PENDING"


def test_worker_discovers_all_tenants_independently(db):
    _seed(
        [
            _entry("tenant-a", "InvoiceSettled"),
            _entry("tenant-b", "PaymentAllocated"),
            _entry("tenant-b", "PaymentRecorded"),
        ]
    )

    result = OutboxWorker(TestingSessionLocal).run_once()

    assert result.tenants == 2
    assert result.published == 2
    assert result.deferred_pending == 1
    assert result.healthy


def test_deferred_entries_do_not_starve_actionable_ones(db):
    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    stale = [
        _entry(
            "tenant-a",
            "PaymentRecorded",
            event_id=f"deferred-{index}",
            created_at=base + timedelta(seconds=index),
        )
        for index in range(150)
    ]
    actionable = _entry(
        "tenant-a",
        "InvoiceSettled",
        created_at=base - timedelta(seconds=1),
    )
    _seed([*stale, actionable])

    result = OutboxWorker(TestingSessionLocal, batch_size=25).run_once()

    assert result.published == 1
    assert result.deferred_pending == 150
    assert _status("event-tenant-a-InvoiceSettled") == "PUBLISHED"


def test_publish_failure_marks_entry_failed_and_reports_unhealthy(db):
    _seed([_entry("tenant-a", "InvoiceSettled")])

    result = OutboxWorker(
        TestingSessionLocal, publisher=FailingPublisher(),
    ).run_once()

    assert result.published == 0
    assert result.failed == 1
    assert result.errors == 0
    assert not result.healthy
    assert _status("event-tenant-a-InvoiceSettled") == "FAILED"


def test_deferred_set_is_exactly_the_owner_closed_paths():
    assert DEFERRED_EVENT_TYPES == frozenset(
        {"PaymentRecorded", "AttendanceRecorded"}
    )


def test_repository_exclusion_filters_at_source(db):
    _seed(
        [
            _entry("tenant-a", "PaymentRecorded"),
            _entry("tenant-a", "InvoiceSettled"),
        ]
    )
    session = TestingSessionLocal()
    try:
        repo = SqlAlchemyOutboxEntryRepository(session, "tenant-a")
        excluded = repo.get_pending_excluding(
            "tenant-a", DEFERRED_EVENT_TYPES,
        )
        assert [entry.event_type for entry in excluded] == ["InvoiceSettled"]
        assert len(repo.get_pending("tenant-a")) == 2
        assert len(repo.get_pending_excluding("tenant-a", frozenset())) == 2
    finally:
        session.close()
