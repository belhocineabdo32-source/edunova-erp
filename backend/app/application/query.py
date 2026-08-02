from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

TQuery = TypeVar("TQuery", bound="Query")
TResult = TypeVar("TResult")


class Query:
    """Marker base class for all queries.

    Queries are immutable messages representing a read request.
    They never cause side effects.
    """


class QueryHandler(ABC, Generic[TQuery, TResult]):
    @abstractmethod
    def handle(self, query: TQuery) -> TResult: ...
