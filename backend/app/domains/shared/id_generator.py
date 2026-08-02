from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TypeVar
from uuid import uuid4

from app.domains.shared.identifier import Identifier

TIdentifier = TypeVar("TIdentifier", bound=Identifier)


class IIdGenerator(ABC):
    """Abstract identifier generator.

    Domain code depends on this abstraction so that identifier generation
    strategy (UUID, snowflake, etc.) can be swapped without touching domain
    logic.
    """

    @abstractmethod
    def new_id(self, identifier_type: type[TIdentifier]) -> TIdentifier:
        """Generate a new identifier of the given type."""


class UuidIdGenerator(IIdGenerator):
    """Default implementation that generates UUID4-based identifiers."""

    def new_id(self, identifier_type: type[TIdentifier]) -> TIdentifier:
        if not issubclass(identifier_type, Identifier):
            raise TypeError(
                f"Expected a subclass of Identifier, got {identifier_type}"
            )
        return identifier_type(str(uuid4()))
