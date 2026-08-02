from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import TypeVar

from app.application.unit_of_work import UnitOfWork

T = TypeVar("T")


class TransactionManager(ABC):
    """Coordinates UnitOfWork lifecycle for a unit of work.

    Responsible for:
    - Opening a transaction
    - Committing on success
    - Rolling back on failure
    - Ensuring cleanup regardless of outcome
    """

    @abstractmethod
    def run(
        self,
        work: Callable[[UnitOfWork], T],
        uow: UnitOfWork | None = None,
    ) -> T: ...

    @abstractmethod
    def run_async(
        self,
        work: Callable[[UnitOfWork], T],
        uow: UnitOfWork | None = None,
    ) -> T: ...
