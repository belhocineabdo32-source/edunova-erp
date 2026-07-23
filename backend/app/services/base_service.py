from __future__ import annotations

from sqlalchemy.orm import Session

from app.shared.transaction.unit_of_work import UnitOfWork


class BaseService:
    """
    Base class for all application services.

    Provides access to:
    - Database session
    - UnitOfWork
    """

    def __init__(
        self,
        db: Session,
    ) -> None:

        self.db = db
        self.uow = UnitOfWork(db)
