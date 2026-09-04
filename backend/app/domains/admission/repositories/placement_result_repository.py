from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.admission.entities.placement_result import PlacementResult
from app.domains.admission.identifiers import PlacementResultId
from app.domains.shared.read_repository import IReadRepository


class PlacementResultRepository(
    IReadRepository[PlacementResult, PlacementResultId], ABC
):
    """``admission_placement_results`` contract — **ADR-033 §20.6 (Amendment
    A2) item 3**, at most one row per test.

    ``add`` and reads only. **No ``update`` and no ``remove``**, and the absence
    is the enforcement:

    * §20.6 rules that an override "never rewrites ``recommended_level_id``; it
      is recorded *beside* it". An ``update`` here is the only way that rewrite
      could happen, so the contract does not offer one — ACT-24 field 15 names
      that rewrite as the thing which destroys OD-2's audit trail.
    * §20.5 precedence rule 3 keeps a recorded result forever, whatever the
      Program flag later says, so there is nothing to delete.

    The row carries a ``version`` column because §20.6 tables one; no write
    path consumes it, and it is never exposed at the API boundary (ADR-028 P4).

    ``get_by_test`` is the read that ``uq_placement_result_per_test`` makes
    single-valued, and it is also how ACT-25's gate will ask "does this
    COMPLETED test have a result" without scanning."""

    @abstractmethod
    def add(self, result: PlacementResult) -> None: ...

    @abstractmethod
    def get_by_test(
        self, tenant_id: str, placement_test_id: str
    ) -> PlacementResult | None: ...
