from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domains.admission.entities.admission_request_status_history_entry import (
    AdmissionRequestStatusHistoryEntry,
)
from app.domains.admission.identifiers import AdmissionRequestStatusHistoryEntryId
from app.domains.admission.repositories import (
    AdmissionRequestStatusHistoryRepository,
)
from app.infrastructure.persistence.admission.admission_request_status_history_mapper import (  # noqa: E501
    row_to_status_history_entry,
    status_history_entry_to_row,
)
from app.infrastructure.persistence.admission.admission_request_status_history_table import (  # noqa: E501
    admission_request_status_history_table as _history,
)


class SqlAlchemyAdmissionRequestStatusHistoryRepository(
    AdmissionRequestStatusHistoryRepository
):
    """Tenant-scoped, **append-only** status-history repository — ADR-033
    §19.5 (Amendment A1).

    The class deliberately implements exactly one write, ``add`` (INSERT).
    There is no ``update`` and no ``remove``, and none may be added: §19.5
    requires that no UPDATE and no DELETE path exist at any layer, which is
    what makes the OD-1 item 5 invariant ("history is never silently
    deleted") structural rather than procedural. Because rows are never
    updated, there is no version guard and the table carries no ``version``
    column (§11 leaf precedent).

    Reads stay legal without a tenant scope (P3); writes refuse an unscoped
    repository (ADR-028 §9). Commit-free — the UoW owns the transaction."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(_history.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(
        self, id: AdmissionRequestStatusHistoryEntryId
    ) -> AdmissionRequestStatusHistoryEntry | None:
        row = (
            self._session.execute(
                self._scoped(select(_history).where(_history.c.id == str(id)))
            )
            .mappings()
            .first()
        )
        return row_to_status_history_entry(row) if row else None

    def exists_by_id(self, id: AdmissionRequestStatusHistoryEntryId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_request(
        self, tenant_id: str, admission_request_id: str
    ) -> list[AdmissionRequestStatusHistoryEntry]:
        """Chronological log for one request (``changed_at`` asc, ``id`` asc
        as the deterministic tie-break — two transitions in the same unit of
        work can share a timestamp)."""
        rows = (
            self._session.execute(
                select(_history)
                .where(
                    _history.c.tenant_id == tenant_id,
                    _history.c.admission_request_id == admission_request_id,
                )
                .order_by(_history.c.changed_at.asc(), _history.c.id.asc())
            )
            .mappings()
            .all()
        )
        return [row_to_status_history_entry(r) for r in rows]

    # ---- the only write --------------------------------------------------

    def add(self, entry: AdmissionRequestStatusHistoryEntry) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            _history.insert().values(
                **status_history_entry_to_row(entry, tenant_id=self._tenant_id)
            )
        )
