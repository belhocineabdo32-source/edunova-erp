from __future__ import annotations

from collections.abc import Callable

from app.application.event_publisher import EventPublisher
from app.domains.shared.domain_event import DomainEvent


class InMemoryEventPublisher(EventPublisher):
    def __init__(self) -> None:
        self._handlers: dict[type[DomainEvent], list[Callable[[DomainEvent], None]]] = {}

    def publish(self, event: DomainEvent) -> None:
        handlers = self._handlers.get(type(event), [])
        for handler in handlers:
            handler(event)

    def publish_many(self, events: list[DomainEvent]) -> None:
        for event in events:
            self.publish(event)

    def subscribe(
        self,
        event_type: type[DomainEvent],
        handler: Callable[[DomainEvent], None],
    ) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
