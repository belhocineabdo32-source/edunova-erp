from __future__ import annotations

from datetime import date

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.orm import Session

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.identifiers import AdmissionRequestId
from app.domains.admission.repositories import AdmissionRequestRepository
from app.domains.admission.value_objects.admission_status import AdmissionStatus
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

    def list_by_follow_up_date(
        self, tenant_id: str, due_on: date
    ) -> list[AdmissionRequest]:
        """The reception follow-up queue (ACT-19, ADR-033 §19.5).

        One indexed equality on ``next_follow_up_date`` — served by
        ``ix_admission_requests_next_follow_up_date`` — instead of
        aggregating the append-only attempt history per request, which is
        the defect ACT-09/ACT-10 exist to remove.

        **Equality, deliberately not ``<=``.** "Due on or before" is the
        overdue concept, and overdue is Operations Center vocabulary that
        §19.6 keeps forbidden. A request whose date has passed is not
        surfaced here by a rule this act invented; it is surfaced by
        whichever date the caller asks for.

        A NULL ``next_follow_up_date`` never matches, so a request with no
        open follow-up is absent rather than defaulted into the queue.
        Ordering is ``created_at`` asc, ``id`` asc — the longest-waiting
        applicant first, with a deterministic tie-break."""
        rows = (
            self._session.execute(
                select(admission_requests_table)
                .where(admission_requests_table.c.tenant_id == tenant_id)
                .where(
                    admission_requests_table.c.next_follow_up_date == due_on
                )
                .order_by(
                    admission_requests_table.c.created_at.asc(),
                    admission_requests_table.c.id.asc(),
                )
            )
            .mappings()
            .all()
        )
        return [row_to_admission_request(r) for r in rows]

    # The four pre-decision states (ADR-033 §19.3). CONFIRMED and DEFERRED are
    # excluded because each is already a decided outcome, and the three terminal
    # states (ENROLLED, DECLINED, CANCELLED) are excluded because they are
    # closed. Named as a class-level constant so the set is inspectable by a
    # test rather than buried in a query.
    _PENDING_DEMAND_STATUSES = (
        AdmissionStatus.NEW.value,
        AdmissionStatus.WAITING.value,
        AdmissionStatus.CONTACT_SCHEDULED.value,
        AdmissionStatus.CONTACTED.value,
    )

    def count_pending_demand(
        self, tenant_id: str, program_id: str, level_id: str
    ) -> int:
        """The pre-decision pool size for one program/level pair (ACT-21).

        One COUNT over ``admission_requests`` — the demand context §19.5 says a
        management decision records. It is a **count and nothing else**: no
        threshold is applied and no label is derived, because §19.8 refuses the
        recommendation table and ACT-20 still owns aggregation. Returning an
        integer is what keeps this act inside its boundary.

        Served by ``ix_admission_requests_tenant_id`` plus the program/level
        equality; no new index is created, because §19.5 authorizes tenant
        indexes on the three new tables and nothing on this one beyond ACT-19's
        follow-up index."""
        return int(
            self._session.execute(
                select(func.count())
                .select_from(admission_requests_table)
                .where(admission_requests_table.c.tenant_id == tenant_id)
                .where(admission_requests_table.c.program_id == program_id)
                .where(admission_requests_table.c.level_id == level_id)
                .where(
                    admission_requests_table.c.status.in_(
                        self._PENDING_DEMAND_STATUSES
                    )
                )
            ).scalar_one()
        )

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