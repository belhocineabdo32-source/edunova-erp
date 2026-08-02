from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

T = TypeVar("T")


class Repository(ABC, Generic[T]):
    @abstractmethod
    def get(self, object_id: str) -> T | None: ...

    @abstractmethod
    def add(self, obj: T) -> None: ...

    @abstractmethod
    def remove(self, obj: T) -> None: ...

    @abstractmethod
    def exists(self, **filters: object) -> bool: ...
