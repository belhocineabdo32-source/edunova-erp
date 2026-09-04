from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.attendance.entities.learning_session import LearningSession


class LearningSessionPageRepository(ABC):
    """Paged ``learning_sessions`` read port — CAP-02 (operational lists).

    **Segregated from ``LearningSessionRepository`` on purpose**, following the
    CAP-01 precedent (and mirroring ``EnrollmentPageRepository`` without
    sharing an abstraction with it — the two domains keep their own signatures
    and their own order). ``LearningSessionRepository`` is the ratified
    aggregate contract (ADR-032 §4.3/§4.5/§5); a bounded page read is declared
    here instead of widening a certified interface.
    ``SqlAlchemyLearningSessionRepository`` implements both.

    ``limit``/``offset`` are SQL ``LIMIT``/``OFFSET``: the database decides
    which rows travel, so the tenant's sessions are never all loaded and then
    sliced in Python.

    This port adds **no filter vocabulary and no scheduling semantics**. It is
    the tenant list ``GET /sessions`` already serves, bounded — no recurrence,
    no room-as-resource, no holiday calendar, no conflict detection, no
    lesson → session linkage: those remain undecided and unimplemented.
    """

    @abstractmethod
    def list_page_by_tenant(
        self,
        tenant_id: str,
        *,
        limit: int = 20,
        offset: int = 0,
    ) -> list[LearningSession]:
        """One page of the tenant's sessions, in the repository's order.

        Same tenant predicate as ``list_by_tenant`` and the same order —
        ``starts_at`` descending (legacy parity) — with ``id`` ascending as a
        tiebreaker so consecutive pages cannot repeat or drop a row when two
        sessions start at the same instant. The tiebreaker settles ties only;
        it changes no row's position relative to a row with a different
        ``starts_at``.

        The tenant predicate is applied **before** ``LIMIT``/``OFFSET``, so a
        page is a page of that tenant's sessions and another tenant's rows can
        never appear in it (ADR-028 §9 / P3).
        """
        ...
