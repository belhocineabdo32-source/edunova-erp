from __future__ import annotations

from sqlalchemy import delete, insert, select, text, update
from sqlalchemy.orm import Session

from app.domains.attendance.entities.learning_session import LearningSession
from app.domains.attendance.identifiers import LearningSessionId
from app.domains.attendance.repositories import (
    LearningSessionPageRepository,
    LearningSessionRepository,
)
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.attendance.learning_session_mapper import (
    learning_session_to_row,
    row_to_learning_session,
)
from app.infrastructure.persistence.attendance.learning_session_table import (
    learning_session_table,
)


class SqlAlchemyLearningSessionRepository(
    LearningSessionRepository, LearningSessionPageRepository
):
    """Tenant-scoped LearningSession repository (ADR-032 §4/§8, P3).

    - every query/write filtered by ``tenant_id`` (``_scoped``); unscoped
      writes refused
    - optimistic locking: UPDATE ... WHERE version = base → ConflictError (P4)
    - commit-free: no commit/rollback here — UoW owns transactions
    - delete guard (ADR-032 §4.5): ``remove()`` asserts zero
      ``attendance_records.session_id`` references (raw COUNT —
      conservative non-tenant-scoped per BCMP-003 O-3 precedent) →
      ConflictError → 409
    - CAP-02: also implements the segregated ``LearningSessionPageRepository``
      read port, so the operational list is bounded by SQL
      ``LIMIT``/``OFFSET`` instead of a Python slice over the whole tenant.
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(learning_session_table.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: LearningSessionId) -> LearningSession | None:
        row = self._session.execute(
            self._scoped(
                select(learning_session_table).where(
                    learning_session_table.c.id == str(id)
                )
            )
        ).mappings().first()
        return row_to_learning_session(row) if row else None

    def exists_by_id(self, id: LearningSessionId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str) -> list[LearningSession]:
        """Tenant-scoped session list (ListLearningSessions — legacy parity:
        ordered ``starts_at`` desc)."""
        rows = self._session.execute(
            select(learning_session_table)
            .where(learning_session_table.c.tenant_id == tenant_id)
            .order_by(learning_session_table.c.starts_at.desc())
        ).mappings().all()
        return [row_to_learning_session(r) for r in rows]

    def list_page_by_tenant(
        self,
        tenant_id: str,
        *,
        limit: int = 20,
        offset: int = 0,
    ) -> list[LearningSession]:
        """CAP-02 — one page of the tenant's sessions, resolved in SQL.

        Same tenant predicate and same ``starts_at`` desc order as
        ``list_by_tenant``, with ``id`` asc as a tiebreaker so paging over
        sessions sharing a ``starts_at`` neither repeats nor drops a row.
        ``LIMIT``/``OFFSET`` are applied after the predicate, so no unbounded
        tenant read happens and nothing is sliced in Python.
        """
        rows = self._session.execute(
            select(learning_session_table)
            .where(learning_session_table.c.tenant_id == tenant_id)
            .order_by(
                learning_session_table.c.starts_at.desc(),
                learning_session_table.c.id.asc(),
            )
            .limit(limit)
            .offset(offset)
        ).mappings().all()
        return [row_to_learning_session(r) for r in rows]

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, session: LearningSession) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(learning_session_table).values(
                **learning_session_to_row(session, tenant_id=self._tenant_id)
            )
        )

    def update(self, session: LearningSession) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = session._base_version
        result = self._session.execute(
            self._scoped(
                update(learning_session_table)
                .where(learning_session_table.c.id == str(session.id))
                .where(learning_session_table.c.version == expected_version)
            ).values(**learning_session_to_row(session, tenant_id=self._tenant_id))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="LearningSession",
                detail=(
                    f"LearningSession {session.id} was modified by another "
                    "transaction"
                ),
            )
        session._base_version = session.version

    def remove(self, session: LearningSession) -> None:
        """Delete guard (ADR-032 §4.5): a session referenced by any
        ``attendance_records.session_id`` row cannot be deleted →
        ConflictError → 409. No DELETE endpoint exists in the legacy surface
        — capability only."""
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        self._assert_not_referenced(session.id)
        self._session.execute(
            self._scoped(
                delete(learning_session_table).where(
                    learning_session_table.c.id == str(session.id)
                )
            )
        )

    def _assert_not_referenced(self, session_id: LearningSessionId) -> None:
        """Frozen identity guard (ADR-032 §4.5): raw COUNT over
        ``attendance_records`` — conservative non-tenant-scoped per the
        BCMP-003 O-3 precedent (production FK is the database-level
        backstop)."""
        count = self._session.execute(
            text(
                "SELECT COUNT(*) FROM attendance_records "
                "WHERE session_id = :sid"
            ),
            {"sid": str(session_id)},
        ).scalar()
        if count:
            raise ConflictError(
                entity_type="LearningSession",
                detail=(
                    f"LearningSession {session_id} is referenced by {count} "
                    "attendance record(s) — deletion refused (ADR-032 §4.5)"
                ),
            )
