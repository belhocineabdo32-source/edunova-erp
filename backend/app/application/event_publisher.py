from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable

from app.domains.shared.domain_event import DomainEvent


class EventPublisher(ABC):
    """Publishes domain events produced by aggregate roots.

    Events are published after the UnitOfWork commits successfully.
    If the transaction fails, events are discarded — never published for
    rolled-back state changes.

    This is an interface only. Infrastructure implementations
    (message bus, event store, etc.) belong in the Infrastructure layer.
    """

    @abstractmethod
    def publish(self, event: DomainEvent) -> None: ...

    @abstractmethod
    def publish_many(self, events: list[DomainEvent]) -> None: ...

    @abstractmethod
    def subscribe(
        self,
        event_type: type[DomainEvent],
        handler: Callable[[DomainEvent], None],
    ) -> None: ...
