from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domains.admission.entities.admission_management_decision import (
    AdmissionManagementDecision,
)
from app.domains.admission.identifiers import AdmissionManagementDecisionId
from app.domains.admission.repositories import AdmissionManagementDecisionRepository
from app.infrastructure.persistence.admission.admission_management_decision_mapper import (  # noqa: E501
    management_decision_to_row,
    row_to_management_decision,
)
from app.infrastructure.persistence.admission.admission_management_decisions_table import (  # noqa: E501
    admission_management_decisions_table as _decisions,
)


class SqlAlchemyAdmissionManagementDecisionRepository(
    AdmissionManagementDecisionRepository
):
    """Tenant-scoped, **append-only** management-decision repository — ADR-033
    §19.5 (Amendment A1).

    The class deliberately implements exactly one write, ``add`` (INSERT).
    There is no ``update`` and no ``remove``, and none may be added: ACT-21
    field 12 requires the record be durable and preserved and OD-1 item 5
    forbids silent deletion — which is what makes "a decision is never rewritten
    or silently deleted" structural rather than procedural. Because rows are
    never updated there is no version guard and the table carries no ``version``
    column (§11 leaf precedent).

    ``add`` writes a row and nothing else. It creates no group, touches no
    enrollment and does not load the request aggregate: §19.5 rules that
    recording a decision executes nothing, and a repository that reached
    further would be the first place that ruling broke.

    Reads stay legal without a tenant scope (P3); writes refuse an unscoped
    repository (ADR-028 §9). Commit-free — the UoW owns the transaction."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(_decisions.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(
        self, id: AdmissionManagementDecisionId
    ) -> AdmissionManagementDecision | None:
        row = (
            self._session.execute(
                self._scoped(select(_decisions).where(_decisions.c.id == str(id)))
            )
            .mappings()
            .first()
        )
        return row_to_management_decision(row) if row else None

    def exists_by_id(self, id: AdmissionManagementDecisionId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_request(
        self, tenant_id: str, admission_request_id: str
    ) -> list[AdmissionManagementDecision]:
        """Chronological decision history for one request (``decided_at`` asc,
        ``id`` asc as the deterministic tie-break — two decisions recorded in
        the same unit of work can share a timestamp).

        Ascending, like the attempt log: ACT-21 field 12 requires history is
        preserved, and reading it oldest-first is how a superseded decision
        stays visible instead of being hidden behind the latest one."""
        rows = (
            self._session.execute(
                select(_decisions)
                .where(
                    _decisions.c.tenant_id == tenant_id,
                    _decisions.c.admission_request_id == admission_request_id,
                )
                .order_by(_decisions.c.decided_at.asc(), _decisions.c.id.asc())
            )
            .mappings()
            .all()
        )
        return [row_to_management_decision(r) for r in rows]

    # ---- the only write --------------------------------------------------

    def add(self, decision: AdmissionManagementDecision) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            _decisions.insert().values(
                **management_decision_to_row(decision, tenant_id=self._tenant_id)
            )
        )
