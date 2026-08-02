from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")
E = TypeVar("E")


class Result(Generic[T, E]):
    def __init__(self, value: T | None = None, error: E | None = None) -> None:
        self._value = value
        self._error = error

    @classmethod
    def success(cls, value: T) -> Result[T, E]:
        return cls(value=value, error=None)

    @classmethod
    def failure(cls, error: E) -> Result[T, E]:
        return cls(value=None, error=error)

    @property
    def is_success(self) -> bool:
        return self._error is None

    @property
    def is_failure(self) -> bool:
        return self._error is not None

    def unwrap(self) -> T:
        if self._error is not None:
            raise RuntimeError(f"Called unwrap on a failure result: {self._error}")
        assert self._value is not None
        return self._value

    def unwrap_or(self, default: T) -> T:
        if self._error is not None:
            return default
        assert self._value is not None
        return self._value

    def map(self, fn: Callable[[T], T]) -> Result[T, E]:
        if self._error is not None:
            return self
        assert self._value is not None
        return Result.success(fn(self._value))

    def bind(self, fn: Callable[[T], Result[T, E]]) -> Result[T, E]:
        if self._error is not None:
            return self
        assert self._value is not None
        return fn(self._value)

    def error_or_none(self) -> E | None:
        return self._error


@dataclass(frozen=True)
class Failure:
    code: str
    message: str
    details: dict | None = None
