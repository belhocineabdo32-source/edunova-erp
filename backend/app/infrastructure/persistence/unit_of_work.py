from __future__ import annotations

from sqlalchemy.orm import Session

from app.application.unit_of_work import UnitOfWork


class SessionUnitOfWork(UnitOfWork):
    def __init__(self, session: Session) -> None:
        self._session = session

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    def flush(self) -> None:
        self._session.flush()

    @property
    def session(self) -> Session:
        return self._session
