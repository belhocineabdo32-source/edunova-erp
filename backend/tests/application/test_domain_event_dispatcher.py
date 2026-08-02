from __future__ import annotations

from dataclasses import dataclass

import pytest

from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.event_publisher import EventPublisher
from app.application.unit_of_work import UnitOfWork
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class DummyEvent(DomainEvent):
    data: str = ""


@dataclass(kw_only=True)
class DummyAggregate(AggregateRoot[str]):
    name: str = ""

    def do_something(self) -> None:
        self.record_event(DummyEvent(aggregate_id=self.id, aggregate_type="DummyAggregate"))


class FakeUnitOfWork(UnitOfWork):
    def __init__(self) -> None:
        self.committed = False
        self.fail_on_commit = False

    def commit(self) -> None:
        if self.fail_on_commit:
            raise RuntimeError("commit failed")
        self.committed = True

    def rollback(self) -> None:
        pass

    def flush(self) -> None:
        pass


class FakeEventPublisher(EventPublisher):
    def __init__(self) -> None:
        self.published_events: list[DomainEvent] = []

    def publish(self, event: DomainEvent) -> None:
        self.published_events.append(event)

    def publish_many(self, events: list[DomainEvent]) -> None:
        self.published_events.extend(events)

    def subscribe(
        self,
        event_type: type[DomainEvent],
        handler: object,
    ) -> None:
        pass


class TestDomainEventDispatcher:
    def test_dispatches_events_after_commit(self):
        dispatcher = DomainEventDispatcher()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        aggregate = DummyAggregate(id="agg-1")
        aggregate.do_something()

        dispatcher.dispatch(uow, publisher, aggregate)

        assert uow.committed
        assert len(publisher.published_events) == 1
        assert isinstance(publisher.published_events[0], DummyEvent)

    def test_clears_events_from_aggregate(self):
        dispatcher = DomainEventDispatcher()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        aggregate = DummyAggregate(id="agg-1")
        aggregate.do_something()

        dispatcher.dispatch(uow, publisher, aggregate)

        assert aggregate.pull_events() == []

    def test_does_not_publish_if_no_events(self):
        dispatcher = DomainEventDispatcher()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        aggregate = DummyAggregate(id="agg-1")

        dispatcher.dispatch(uow, publisher, aggregate)

        assert uow.committed
        assert publisher.published_events == []

    def test_does_not_publish_if_commit_fails(self):
        dispatcher = DomainEventDispatcher()
        uow = FakeUnitOfWork()
        uow.fail_on_commit = True
        publisher = FakeEventPublisher()
        aggregate = DummyAggregate(id="agg-1")
        aggregate.do_something()

        with pytest.raises(RuntimeError, match="commit failed"):
            dispatcher.dispatch(uow, publisher, aggregate)

        assert publisher.published_events == []

    def test_handles_multiple_aggregates(self):
        dispatcher = DomainEventDispatcher()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        agg1 = DummyAggregate(id="agg-1")
        agg1.do_something()
        agg2 = DummyAggregate(id="agg-2")
        agg2.do_something()

        dispatcher.dispatch(uow, publisher, agg1, agg2)

        assert uow.committed
        assert len(publisher.published_events) == 2

    def test_handles_empty_aggregates(self):
        dispatcher = DomainEventDispatcher()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()

        dispatcher.dispatch(uow, publisher)

        assert not uow.committed
        assert publisher.published_events == []

    def test_preserves_event_order_across_aggregates(self):
        dispatcher = DomainEventDispatcher()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        agg1 = DummyAggregate(id="agg-1")
        agg1.do_something()
        agg2 = DummyAggregate(id="agg-2")
        agg2.do_something()
        agg2.record_event(
            DummyEvent(aggregate_id="agg-2", aggregate_type="DummyAggregate", data="second")
        )

        dispatcher.dispatch(uow, publisher, agg1, agg2)

        assert uow.committed
        assert len(publisher.published_events) == 3
        assert publisher.published_events[0].aggregate_id == "agg-1"
        assert publisher.published_events[1].aggregate_id == "agg-2"
        assert publisher.published_events[2].aggregate_id == "agg-2"
