from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domains.admission.entities.placement_result import PlacementResult
from app.domains.admission.identifiers import PlacementResultId
from app.domains.admission.repositories import PlacementResultRepository
from app.infrastructure.persistence.admission.admission_placement_results_table import (  # noqa: E501
    admission_placement_results_table as _results,
)
from app.infrastructure.persistence.admission.placement_result_mapper import (
    placement_result_to_row,
    row_to_placement_result,
)


class SqlAlchemyPlacementResultRepository(PlacementResultRepository):
    """Tenant-scoped, **add-only** placement-result repository — ADR-033 §20.6
    (Amendment A2) item 3.

    Exactly one write, ``add`` (INSERT). There is no ``update`` and no
    ``remove``, and none may be added:

    * §20.6 rules that an override "never rewrites ``recommended_level_id``; it
      is recorded *beside* it" — and an ``update`` here is the only way that
      rewrite could reach the column. ACT-24 field 15 names it as the thing that
      destroys OD-2's audit trail.
    * §20.5 rule 3 keeps a recorded result forever, whatever the Program flag
      later says, so there is nothing to delete.

    Because no row is ever updated there is no version guard here, even though
    the table carries the ``version`` column §20.6 tables. Writing a second
    result for the same test is refused underneath by
    ``uq_placement_result_per_test`` and, before that, by the test aggregate's
    SCHEDULED guard.

    Reads stay legal without a tenant scope (P3); writes refuse an unscoped
    repository (ADR-028 §9). Commit-free — the UoW owns the transaction."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(_results.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: PlacementResultId) -> PlacementResult | None:
        row = (
            self._session.execute(
                self._scoped(select(_results).where(_results.c.id == str(id)))
            )
            .mappings()
            .first()
        )
        return row_to_placement_result(row) if row else None

    def exists_by_id(self, id: PlacementResultId) -> bool:
        return self.get_by_id(id) is not None

    def get_by_test(
        self, tenant_id: str, placement_test_id: str
    ) -> PlacementResult | None:
        """The one result of one test, or ``None``.

        Single-valued by construction: ``uq_placement_result_per_test`` permits
        at most one row per test (§20.6 item 3), so this returns an entity rather
        than a list and no "latest" selection is made anywhere."""
        row = (
            self._session.execute(
                select(_results).where(
                    _results.c.tenant_id == tenant_id,
                    _results.c.placement_test_id == placement_test_id,
                )
            )
            .mappings()
            .first()
        )
        return row_to_placement_result(row) if row else None

    # ---- the only write --------------------------------------------------

    def add(self, result: PlacementResult) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            _results.insert().values(
                **placement_result_to_row(result, tenant_id=self._tenant_id)
            )
        )
