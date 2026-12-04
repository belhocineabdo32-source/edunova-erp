from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.shared.read_repository import IReadRepository
from app.domains.student.entities.guardian import Guardian
from app.domains.student.identifiers import GuardianId


class GuardianRepository(IReadRepository[Guardian, GuardianId], ABC):
    """``guardians`` contract — **ADR-037 §18.5 table (1)**.

    Implementations must be tenant-scoped (§9/P3 — ``_scoped()``;
    unscoped writes refused, ADR-028 §9), commit-free (the UoW owns the
    transaction) and version-guarded (P4 — ``UPDATE … WHERE version =
    base`` -> ``ConflictError`` -> 409). §18.9: *"Cross-tenant links are
    impossible by construction — the repository is ``_scoped()`` on every
    read (§9) and both sides of the link carry ``tenant_id``."*

    **No ``remove`` and no ``delete``.** §18.10 item 2 leaves guardian
    deletion undecided in as many words: *"No ``DELETE`` on
    ``guardians``, no cascade from ``students``, no orphan cleanup. An
    unlinked guardian row is retained."* The one physical delete this
    amendment authorizes belongs to the link port, not here.

    **``search`` may legitimately return several rows.** §18.10 item 1:
    *"Guardian search at registration is a read that **may legitimately
    return several rows**; deciding when two rows are the same person
    needs evidence no source provides."* So the search is a plain
    contains-match over the two authorized search columns, with no
    normalisation, no fuzzy matching, no ranking and no "best match" —
    and there is deliberately **no ``find_by_phone`` returning a single
    guardian**, because a port shaped like that is the deduplication rule
    item 1 withholds. Reuse is operator-selected against this list.

    **No ``merge``.** ``MergeGuardians`` is named and refused by §18.10
    item 1.
    """

    @abstractmethod
    def add(self, guardian: Guardian) -> None: ...

    @abstractmethod
    def update(self, guardian: Guardian) -> None: ...

    @abstractmethod
    def list_by_tenant(
        self, tenant_id: str, limit: int = 20, offset: int = 0
    ) -> list[Guardian]:
        """Browse the tenant's guardians — ``GET /guardians`` without ``?q``.

        The unfiltered page in the Students limit/offset convention
        (ADR-043 pilot pagination): ``created_at`` desc + ``id`` asc, one
        SQL page, no pagination metadata. Defaults keep existing callers
        (e.g. the ACT-16 demo seed probe) working unchanged."""
        ...

    @abstractmethod
    def search(
        self, tenant_id: str, term: str, limit: int = 50
    ) -> list[Guardian]:
        """Guardian search-and-reuse read (§4.3 capability row).

        Matches ``full_name``, ``full_name_ar`` or ``phone``; ordered
        deterministically; **several rows are a valid answer**."""
        ...
