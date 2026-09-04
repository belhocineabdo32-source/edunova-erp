from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.student.entities.student import Student


class StudentSearchRepository(ABC):
    """Paged ``students`` read port — CAP-01 (server-side student search).

    **Segregated from ``StudentRepository`` on purpose.** That port is the
    ratified aggregate contract (ADR-037 §9) and every implementor of it —
    production and test — satisfies it today; a page-and-filter read is a
    different concern from the aggregate's load/save surface, so it is
    declared here instead of widening a certified interface. The SqlAlchemy
    repository implements both.

    **The Guardian restraint applies verbatim.** ADR-037 §18.10 item 1
    withholds normalisation, fuzzy matching, ranking, "best match" and
    de-duplication for guardian search; nothing about students authorizes
    any of it either. This port is a plain case-insensitive contains-match
    over the authorized columns: several rows are a valid answer, the order
    is deterministic but carries **no relevance meaning**, and the operator
    reads the list and picks.

    ``limit``/``offset`` are SQL ``LIMIT``/``OFFSET`` — the page is bounded
    by the database, never by a Python slice over a whole-tenant read.
    """

    @abstractmethod
    def search(
        self,
        tenant_id: str,
        term: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Student]:
        """One page of the tenant's students, in the repository's order.

        ``term is None`` is the **unfiltered** page — the ``GET /students``
        read with no ``?q`` (behaviour preserved). A term is a
        case-insensitive contains-match over ``first_name``, ``last_name``,
        ``first_name_ar``, ``last_name_ar``, ``student_code``, ``phone`` and
        ``email`` — those seven columns and nothing else. A term that is
        empty once stripped matches nothing (the Guardian ``search``
        precedent: an empty needle never means "the whole tenant").

        Tenant scope is a parameter of the read, never of the caller's
        input: ``tenant_id`` comes from the authenticated principal
        (ADR-027) and the repository is additionally ``_scoped()``.
        """
        ...
