from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LevelCreated(DomainEvent):
    level_id: str
    program_id: str
    code: str
    sequence_number: int
