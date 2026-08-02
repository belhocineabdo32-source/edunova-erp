from __future__ import annotations

from abc import ABC

from app.application.event_publisher import EventPublisher
from app.application.transaction import TransactionManager
from app.application.unit_of_work import UnitOfWork


class ApplicationService(ABC):
    """Base abstraction for application services.

    An ApplicationService coordinates:
    - Repositories (injected by the concrete service)
    - UnitOfWork (via TransactionManager)
    - Event publishing (after successful commit)

    Application services contain NO business logic.
    Business logic lives in domain aggregates, services, and policies.
    Application services only orchestrate: load → execute → save → publish.
    """

    def __init__(
        self,
        uow: UnitOfWork | None = None,
        transaction_manager: TransactionManager | None = None,
        event_publisher: EventPublisher | None = None,
    ) -> None:
        self._uow = uow
        self._transaction_manager = transaction_manager
        self._event_publisher = event_publisher
