from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

IdT = TypeVar("IdT")


@dataclass(kw_only=True)
class Entity(Generic[IdT]):
    id: IdT

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Entity):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)
