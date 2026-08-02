from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

T = TypeVar("T")
TId = TypeVar("TId")


class IReadRepository(ABC, Generic[T, TId]):
    @abstractmethod
    def get_by_id(self, id: TId) -> T | None: ...

    @abstractmethod
    def exists_by_id(self, id: TId) -> bool: ...
