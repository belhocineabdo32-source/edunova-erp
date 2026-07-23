from __future__ import annotations

from sqlalchemy.orm import Session


class UnitOfWork:
    """
    Manages a database transaction.

    The UnitOfWork is responsible for committing or rolling back
    a transaction. Repositories must never call commit() directly.

    Example:

        with UnitOfWork(db) as uow:

            repo.add(obj)

            repo.update(...)

            uow.commit()
    """

    def __init__(
        self,
        db: Session,
    ) -> None:

        self.db = db

        self._committed = False

    # ---------------------------------
    # Context Manager
    # ---------------------------------

    def __enter__(self) -> "UnitOfWork":

        return self

    def __exit__(
        self,
        exc_type,
        exc,
        traceback,
    ) -> None:

        if exc_type is not None:
            self.rollback()

            return

        if not self._committed:
            self.rollback()

    # ---------------------------------
    # Commit
    # ---------------------------------

    def commit(self) -> None:

        self.db.commit()

        self._committed = True

    # ---------------------------------
    # Rollback
    # ---------------------------------

    def rollback(self) -> None:

        self.db.rollback()

    # ---------------------------------
    # Flush
    # ---------------------------------

    def flush(self) -> None:

        self.db.flush()

    # ---------------------------------
    # Refresh
    # ---------------------------------

    def refresh(
        self,
        obj,
    ) -> None:

        self.db.refresh(obj)
