from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar
from uuid import UUID

TCommand = TypeVar("TCommand", bound="Command")
TResult = TypeVar("TResult")


class Command:
    """Marker base class for all commands.

    Commands are immutable messages representing a business intent.
    They are named in imperative mood: CreateEnrollment, CancelInvoice, etc.
    """

    def __init__(self) -> None:
        self._command_id: UUID | None = None

    @property
    def command_id(self) -> UUID:
        if self._command_id is None:
            from uuid import uuid4

            self._command_id = uuid4()
        return self._command_id


class CommandHandler(ABC, Generic[TCommand, TResult]):
    @abstractmethod
    def handle(self, command: TCommand) -> TResult: ...
