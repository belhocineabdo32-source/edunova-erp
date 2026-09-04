from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.identifiers import AdmissionRequestId
from app.domains.shared.read_repository import IReadRepository


class AdmissionRequestRepository(
    IReadRepository[AdmissionRequest, AdmissionRequestId], ABC
):
    """AdmissionRequest repository contract (ADR-033 §5/§6/§11).

    Implementations must be tenant-scoped (P3 — ``_scoped()``; unscoped
    writes refused), commit-free (UoW-owned), version-guarded (P4 — UPDATE
    ... WHERE version = base -> ConflictError -> 409), and delete-guarded
    (ADR-033 §5.5 — referenced by ``admission_notes`` -> ConflictError
    -> 409)."""

    @abstractmethod
    def add(self, request: AdmissionRequest) -> None: ...

    @abstractmethod
    def update(self, request: AdmissionRequest) -> None: ...

    @abstractmethod
    def remove(self, request: AdmissionRequest) -> None: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[AdmissionRequest]: ...

    @abstractmethod
    def list_by_follow_up_date(
        self, tenant_id: str, due_on: date
    ) -> list[AdmissionRequest]:
        """The reception follow-up queue (ACT-19, ADR-033 §19.5).

        Equality on ``next_follow_up_date``, not ``<=``: "due or overdue" is
        Operations Center vocabulary that §19.6 keeps forbidden. NULL never
        matches, so a request with no open follow-up is absent rather than
        defaulted in."""
        ...

    @abstractmethod
    def count_pending_demand(
        self, tenant_id: str, program_id: str, level_id: str
    ) -> int:
        """How many requests are still awaiting a decision for one
        program/level pair (ACT-21, ADR-033 §19.5 "the demand context the
        decision answers").

        **A count, not a recommendation.** It returns an integer and nothing
        else — no threshold, no label, no advice. §19.8 refuses a
        recommendation table and ACT-20 (demand aggregation) remains blocked on
        the owner's threshold decision, so this method must not grow a verdict:
        the moment it returns "urgent" or "insufficient" it has done ACT-20's
        work without ACT-20's authorization.

        Counted are the four pre-decision states — NEW, WAITING,
        CONTACT_SCHEDULED, CONTACTED. CONFIRMED and DEFERRED are excluded as
        already-decided outcomes, and the three terminal states (ENROLLED,
        DECLINED, CANCELLED) are excluded as closed."""
        ...