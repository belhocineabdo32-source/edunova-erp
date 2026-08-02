from dataclasses import dataclass
from uuid import UUID

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class SessionId(ValueObject):
    value: UUID

    def __str__(self) -> str:
        return str(self.value)
