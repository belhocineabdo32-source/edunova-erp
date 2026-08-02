from __future__ import annotations

from uuid import uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.finance.aggregates.cash_session import CashSession
from app.domains.finance.repositories.cash_session_repository import (
    CashSessionRepository,
)
from app.domains.finance.value_objects.session_status import SessionStatus
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.finance.cash_session_mapper import (
    cash_session_to_row,
    row_to_cash_session,
)
from app.infrastructure.persistence.finance.tables import cash_session_table


class SqlAlchemyCashSessionRepository(CashSessionRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def next_id(self) -> str:
        return str(uuid4())

    def add(self, session: CashSession) -> None:
        self._session.execute(
            insert(cash_session_table).values(**cash_session_to_row(session))
        )

    def get(self, object_id: str) -> CashSession | None:
        return self.get_by_id(object_id)

    def get_by_id(self, session_id: str) -> CashSession | None:
        row = (
            self._session.execute(
                select(cash_session_table).where(cash_session_table.c.id == session_id)
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        return row_to_cash_session(row)

    def exists_by_id(self, id: str) -> bool:
        result = self._session.execute(
            select(cash_session_table.c.id).where(cash_session_table.c.id == id)
        ).first()
        return result is not None

    def get_active_by_cashier(self, cashier_id: str) -> CashSession | None:
        active_statuses = [SessionStatus.OPEN, SessionStatus.RECEIVING_PAYMENTS]
        row = (
            self._session.execute(
                select(cash_session_table)
                .where(cash_session_table.c.cashier_id == cashier_id)
                .where(cash_session_table.c.status.in_(active_statuses))
                .order_by(cash_session_table.c.created_at.desc())
                .limit(1)
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        return row_to_cash_session(row)

    def update(self, session: CashSession) -> None:
        expected_version = session._base_token.version
        result = self._session.execute(
            update(cash_session_table)
            .where(cash_session_table.c.id == session.id)
            .where(cash_session_table.c.version == expected_version)
            .values(**cash_session_to_row(session))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="CashSession",
                detail=f"CashSession {session.id} was modified by another transaction",
            )

    def remove(self, session: CashSession) -> None:
        self._session.execute(
            delete(cash_session_table).where(cash_session_table.c.id == session.id)
        )

    def exists(self, **filters: object) -> bool:
        query = select(cash_session_table.c.id)
        for key, value in filters.items():
            column = getattr(cash_session_table.c, key, None)
            if column is not None:
                query = query.where(column == value)
            else:
                msg = f"Unknown filter column: {key}"
                raise ValueError(msg)
        result = self._session.execute(query).first()
        return result is not None
