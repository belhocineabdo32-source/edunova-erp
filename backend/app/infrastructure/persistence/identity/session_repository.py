from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.identity.entities.session import Session as IdentitySession
from app.domains.identity.identifiers import SessionId
from app.domains.identity.repositories.identity_repositories import ISessionRepository
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import UserId
from app.infrastructure.persistence.identity.session_mapper import (
    row_to_session,
    session_to_row,
)
from app.infrastructure.persistence.identity.tables import identity_sessions_table


class SqlAlchemySessionRepository(ISessionRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def next_id(self) -> SessionId:
        return SessionId(str(uuid4()))

    def add(self, session: IdentitySession) -> None:
        self._session.execute(
            insert(identity_sessions_table).values(**session_to_row(session))
        )

    def get(self, session_id: str) -> IdentitySession | None:
        return self._load_session(session_id)

    def get_by_id(self, session_id: SessionId) -> IdentitySession | None:
        return self._load_session(str(session_id))

    def exists_by_id(self, id: SessionId) -> bool:
        return self._exists_by_column("id", str(id))

    def get_by_refresh_token_hash(self, refresh_token_hash: str) -> IdentitySession | None:
        row = self._session.execute(
            select(identity_sessions_table).where(
                identity_sessions_table.c.refresh_token_hash == refresh_token_hash
            )
        ).mappings().one_or_none()
        return row_to_session(row) if row is not None else None

    def list_by_user(self, user_id: UserId) -> list[IdentitySession]:
        rows = self._session.execute(
            select(identity_sessions_table)
            .where(identity_sessions_table.c.user_id == str(user_id))
            .order_by(identity_sessions_table.c.issued_at.desc())
        ).mappings().all()
        return [row_to_session(row) for row in rows]

    def list_active_by_user(self, user_id: UserId) -> list[IdentitySession]:
        now = datetime.now(timezone.utc)
        rows = self._session.execute(
            select(identity_sessions_table)
            .where(identity_sessions_table.c.user_id == str(user_id))
            .where(identity_sessions_table.c.revoked_at.is_(None))
            .where(identity_sessions_table.c.expires_at >= now)
            .order_by(identity_sessions_table.c.issued_at.desc())
        ).mappings().all()
        return [row_to_session(row) for row in rows]

    def update(self, session: IdentitySession) -> None:
        expected_version = session._base_token.version
        result = self._session.execute(
            update(identity_sessions_table)
            .where(identity_sessions_table.c.id == str(session.id))
            .where(identity_sessions_table.c.version == expected_version)
            .values(**session_to_row(session))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Session",
                detail=f"Session {session.id} was modified by another transaction",
            )

    def remove(self, session: IdentitySession) -> None:
        self._session.execute(
            delete(identity_sessions_table).where(
                identity_sessions_table.c.id == str(session.id)
            )
        )

    def exists(self, **filters: object) -> bool:
        query = select(identity_sessions_table.c.id)
        for key, value in filters.items():
            column = getattr(identity_sessions_table.c, key, None)
            if column is None:
                raise ValueError(f"Unknown filter column: {key}")
            query = query.where(column == value)
        return self._session.execute(query).first() is not None

    def _load_session(self, session_id: str) -> IdentitySession | None:
        row = self._session.execute(
            select(identity_sessions_table).where(identity_sessions_table.c.id == session_id)
        ).mappings().one_or_none()
        return row_to_session(row) if row is not None else None

    def _exists_by_column(self, column_name: str, value: str) -> bool:
        column = getattr(identity_sessions_table.c, column_name)
        return self._session.execute(select(column).where(column == value)).first() is not None
