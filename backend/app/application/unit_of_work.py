from __future__ import annotations

from abc import ABC, abstractmethod


class UnitOfWork(ABC):
    """Application-level transaction boundary.

    Repositories must never call commit() or rollback() directly.
    Transaction lifecycle belongs exclusively to UnitOfWork implementations.
    """

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...

    @abstractmethod
    def flush(self) -> None: ...
