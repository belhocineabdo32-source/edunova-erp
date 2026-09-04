from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domains.admission.entities.admission_contact_attempt import (
    AdmissionContactAttempt,
)
from app.domains.admission.identifiers import AdmissionContactAttemptId
from app.domains.admission.repositories import AdmissionContactAttemptRepository
from app.infrastructure.persistence.admission.admission_contact_attempt_mapper import (  # noqa: E501
    contact_attempt_to_row,
    row_to_contact_attempt,
)
from app.infrastructure.persistence.admission.admission_contact_attempts_table import (  # noqa: E501
    admission_contact_attempts_table as _attempts,
)


class SqlAlchemyAdmissionContactAttemptRepository(AdmissionContactAttemptRepository):
    """Tenant-scoped, **append-only** contact-attempt repository — ADR-033
    §19.5 (Amendment A1).

    The class deliberately implements exactly one write, ``add`` (INSERT).
    There is no ``update`` and no ``remove``, and none may be added: the
    table is append-only, BR-105 records every attempt, and OD-1 item 5
    forbids silent deletion — which is what makes "an attempt is never
    silently deleted" structural rather than procedural. Because rows are
    never updated there is no version guard and the table carries no
    ``version`` column (§11 leaf precedent).

    Reads stay legal without a tenant scope (P3); writes refuse an unscoped
    repository (ADR-028 §9). Commit-free — the UoW owns the transaction."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(_attempts.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(
        self, id: AdmissionContactAttemptId
    ) -> AdmissionContactAttempt | None:
        row = (
            self._session.execute(
                self._scoped(select(_attempts).where(_attempts.c.id == str(id)))
            )
            .mappings()
            .first()
        )
        return row_to_contact_attempt(row) if row else None

    def exists_by_id(self, id: AdmissionContactAttemptId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_request(
        self, tenant_id: str, admission_request_id: str
    ) -> list[AdmissionContactAttempt]:
        """Chronological attempt history for one request (``attempted_at``
        asc, ``id`` asc as the deterministic tie-break — two attempts
        recorded in the same unit of work can share a timestamp)."""
        rows = (
            self._session.execute(
                select(_attempts)
                .where(
                    _attempts.c.tenant_id == tenant_id,
                    _attempts.c.admission_request_id == admission_request_id,
                )
                .order_by(_attempts.c.attempted_at.asc(), _attempts.c.id.asc())
            )
            .mappings()
            .all()
        )
        return [row_to_contact_attempt(r) for r in rows]

    # ---- the only write --------------------------------------------------

    def add(self, attempt: AdmissionContactAttempt) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            _attempts.insert().values(
                **contact_attempt_to_row(attempt, tenant_id=self._tenant_id)
            )
        )
