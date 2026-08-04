from __future__ import annotations

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.orm import Session

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.identifiers import AdmissionRequestId
from app.domains.admission.repositories import AdmissionRequestRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.admission.admission_notes_table import (
    admission_notes_table,
)
from app.infrastructure.persistence.admission.admission_request_mapper import (
    admission_request_to_row,
    row_to_admission_request,
)
from app.infrastructure.persistence.admission.admission_requests_table import (
    admission_requests_table,
)


class SqlAlchemyAdmissionRequestRepository(AdmissionRequestRepository):
    """Tenant-scoped AdmissionRequest repository (ADR-033 §6/§11, P3).

    - every query/write filtered by ``tenant_id`` (``_scoped``); unscoped
      writes refused (ADR-028 §9)
    - optimistic locking: UPDATE ... WHERE version = base -> ConflictError
      (P4)
    - commit-free: no commit/rollback here — UoW owns transactions
    - delete guard (ADR-033 §5.5): ``admission_requests`` is referenced by
      ``admission_notes`` — raw COUNT probe -> ConflictError -> 409
      (BCMP-003/004/005 ``_assert_not_referenced`` pattern; conservative
      non-tenant-scoped per BCMP-003 O-3 precedent)
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(
                admission_requests_table.c.tenant_id == self._tenant_id
            )
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: AdmissionRequestId) -> AdmissionRequest | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(admission_requests_table).where(
                        admission_requests_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_admission_request(row) if row else None

    def exists_by_id(self, id: AdmissionRequestId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str) -> list[AdmissionRequest]:
        """Tenant-scoped list ordered ``created_at`` desc (query parity —
        ADR-033 §7)."""
        rows = (
            self._session.execute(
                select(admission_requests_table)
                .where(admission_requests_table.c.tenant_id == tenant_id)
                .order_by(admission_requests_table.c.created_at.desc())
            )
            .mappings()
            .all()
        )
        return [row_to_admission_request(r) for r in rows]

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, request: AdmissionRequest) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(admission_requests_table).values(
                **admission_request_to_row(request, tenant_id=self._tenant_id)
            )
        )

    def update(self, request: AdmissionRequest) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = request._base_version
        result = self._session.execute(
            self._scoped(
                update(admission_requests_table)
                .where(admission_requests_table.c.id == str(request.id))
                .where(admission_requests_table.c.version == expected_version)
            ).values(
                **admission_request_to_row(request, tenant_id=self._tenant_id)
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="AdmissionRequest",
                detail=(
                    f"AdmissionRequest {request.id} was modified by another "
                    "transaction"
                ),
            )
        request._base_version = request.version

    def remove(self, request: AdmissionRequest) -> None:
        """Delete guard (ADR-033 §5.5): referenced by ``admission_notes``
        -> ConflictError -> 409 (raw COUNT, conservative non-tenant-scoped
        per BCMP-003 O-3 precedent); the DDD layer never cascades."""
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        count = self._session.execute(
            select(func.count())
            .select_from(admission_notes_table)
            .where(
                admission_notes_table.c.admission_request_id == str(request.id)
            )
        ).scalar_one()
        if count:
            raise ConflictError(
                entity_type="AdmissionRequest",
                detail=(
                    f"AdmissionRequest {request.id} has {count} admission "
                    "note(s) and cannot be deleted"
                ),
            )
        self._session.execute(
            self._scoped(
                delete(admission_requests_table).where(
                    admission_requests_table.c.id == str(request.id)
                )
            )
        )