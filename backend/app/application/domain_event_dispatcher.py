from __future__ import annotations

from app.application.event_publisher import EventPublisher
from app.application.unit_of_work import UnitOfWork
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.domain_event import DomainEvent


class DomainEventDispatcher:
    """Orchestrates post-commit domain event dispatch.

    Commits the UnitOfWork, then pulls events from all provided aggregates
    and publishes them through the EventPublisher. Events are automatically
    cleared from aggregates via pull_events().

    Stateless and BC-agnostic — safe to inject as a singleton.
    """

    def dispatch(
        self,
        uow: UnitOfWork,
        publisher: EventPublisher,
        *aggregates: AggregateRoot,
    ) -> None:
        if not aggregates:
            return

        uow.commit()

        all_events: list[DomainEvent] = []
        for aggregate in aggregates:
            all_events.extend(aggregate.pull_events())

        if all_events:
            publisher.publish_many(all_events)
