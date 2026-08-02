from __future__ import annotations

from dataclasses import dataclass, field
from typing import Generic

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.entity import Entity, IdT


@dataclass(kw_only=True)
class AggregateRoot(Entity[IdT], Generic[IdT]):
    _events: list[DomainEvent] = field(default_factory=list, repr=False)
    _version: int = field(default=1, repr=False)
    _base_version: int = field(default=0, repr=False)

    def record_event(self, event: DomainEvent) -> None:
        self._events.append(event)

    def pull_events(self) -> list[DomainEvent]:
        events = list(self._events)
        self._events.clear()
        return events

    @property
    def version(self) -> int:
        return self._version

    def _increment_version(self) -> None:
        self._version += 1
