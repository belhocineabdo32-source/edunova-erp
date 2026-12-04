from __future__ import annotations

from app.application.event_publisher import EventPublisher
from app.application.transactional_publisher import TransactionalPublisher
from app.application.unit_of_work import UnitOfWork
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.domain_event import DomainEvent


class DomainEventDispatcher:
    """Orchestrates domain event dispatch with transactional outbox support.

    Two modes depending on whether the publisher satisfies the
    TransactionalPublisher protocol:

    Transactional mode (satisfies TransactionalPublisher):
        1. Pull events from aggregates
        2. Write events to outbox (same DB transaction as business state)
        3. Commit — business state + outbox fact committed atomically
        4. After commit, OutboxProcessor polls and publishes

    Non-transactional mode (does not satisfy TransactionalPublisher):
        1. Commit the UnitOfWork
        2. Pull events from aggregates
        3. Publish events post-commit

    In both modes, events are cleared from aggregates via pull_events().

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

        # Collect events from all aggregates before any state change.
        all_events: list[DomainEvent] = []
        for aggregate in aggregates:
            all_events.extend(aggregate.pull_events())

        if isinstance(publisher, TransactionalPublisher):
            # Transactional mode: write events to the outbox within the
            # SAME transaction as the business state. This guarantees
            # atomicity: business state + outbox fact committed together,
            # or both rolled back. After commit, OutboxProcessor publishes.
            if all_events:
                publisher.publish_many(all_events)
            uow.commit()
        else:
            # Non-transactional mode: commit first, then publish.
            uow.commit()
            if all_events:
                publisher.publish_many(all_events)
