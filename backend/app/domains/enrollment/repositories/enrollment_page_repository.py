from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.enrollment.entities.enrollment import Enrollment


class EnrollmentPageRepository(ABC):
    """Paged ``enrollments`` read port — CAP-02 (operational list pagination).

    **Segregated from ``EnrollmentRepository`` on purpose**, following the
    CAP-01 precedent. That port is the ratified aggregate contract (ADR-029
    §6.4/§9) and every implementor of it satisfies it today — including
    ``InMemoryEnrollmentRepository`` in the application tests — so a bounded
    page read is declared here instead of widening a certified interface.
    ``SqlAlchemyEnrollmentRepository`` implements both.

    ``limit``/``offset`` are SQL ``LIMIT``/``OFFSET``: the database decides
    which rows travel, so the tenant's collection is never materialized to be
    sliced in Python afterwards.

    This port adds **no filter vocabulary**. Its three optional predicates are
    exactly the three ``GET /enrollments`` already resolves —
    ``status``/``student_id``/``group_id`` — with the same meanings (in
    particular ``group_id`` is the CURRENT group, ACT-10/E-5; closed
    membership is history and never a roster row). No academic year, no
    capacity, no occupancy: those remain undecided and unimplemented.
    """

    @abstractmethod
    def list_page(
        self,
        *,
        status: str | None = None,
        student_id: str | None = None,
        group_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Enrollment]:
        """One page of the tenant's enrollments, in the repository's order.

        Every predicate left as ``None`` is simply absent from the statement,
        so no argument at all is the unfiltered page. Predicates are applied
        **before** ``LIMIT``/``OFFSET``, so a page is a page of the filtered
        result and not a filtered page.

        Tenant scope is the repository's, never the caller's input: the
        implementation is ``_scoped()`` on the authenticated tenant (ADR-027 /
        ID-008A F4), so a ``group_id`` or ``student_id`` from another tenant
        matches nothing rather than confirming that it exists.

        Order is ``created_at`` ascending — the order the four unpaged reads
        already return — with ``id`` ascending as a tiebreaker so that
        consecutive pages cannot repeat or drop a row when timestamps collide.
        The tiebreaker settles ties only; it carries no ranking meaning and
        changes no row's position relative to a row with a different
        ``created_at``.
        """
        ...
