from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domains.admission.entities.placement_level_override import (
    PlacementLevelOverride,
)
from app.domains.admission.identifiers import PlacementLevelOverrideId
from app.domains.admission.repositories import PlacementLevelOverrideRepository
from app.infrastructure.persistence.admission.admission_placement_level_overrides_table import (  # noqa: E501
    admission_placement_level_overrides_table as _overrides,
)
from app.infrastructure.persistence.admission.placement_level_override_mapper import (  # noqa: E501
    placement_level_override_to_row,
    row_to_placement_level_override,
)


class SqlAlchemyPlacementLevelOverrideRepository(PlacementLevelOverrideRepository):
    """Tenant-scoped, **append-only** placement-level-override repository —
    ADR-033 §20.6 (Amendment A2) item 4.

    §20.6: "**No UPDATE and no DELETE path may exist at any layer**". This class
    is that layer's compliance: exactly one write, ``add`` (INSERT), and no
    ``update`` or ``remove`` method exists to be called, mocked or routed to.
    Because rows are never updated there is no version guard and the table
    carries no ``version`` column (§11 leaf precedent).

    ``add`` writes a row and nothing else. It does not touch
    ``admission_placement_results`` — so ``recommended_level_id`` stays exactly
    as recorded and the override sits beside it — and it touches no enrollment,
    which E-1 forbids Admission outright.

    Reads stay legal without a tenant scope (P3); writes refuse an unscoped
    repository (ADR-028 §9). Commit-free — the UoW owns the transaction."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(_overrides.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(
        self, id: PlacementLevelOverrideId
    ) -> PlacementLevelOverride | None:
        row = (
            self._session.execute(
                self._scoped(select(_overrides).where(_overrides.c.id == str(id)))
            )
            .mappings()
            .first()
        )
        return row_to_placement_level_override(row) if row else None

    def exists_by_id(self, id: PlacementLevelOverrideId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_result(
        self, tenant_id: str, placement_result_id: str
    ) -> list[PlacementLevelOverride]:
        """The override trail for one result, oldest first.

        ``decided_at`` asc with ``id`` asc as the deterministic tie-break (two
        overrides appended in one unit of work can share a timestamp) — the
        ``admission_management_decisions`` read precedent.

        Oldest-first, and unreduced: no "effective level" is computed from the
        trail. Picking a winner among N rows is derivation (§20.6 forbids it in
        every form), and §20.10 item 5 has not even ruled that a second override
        is a legitimate operation."""
        rows = (
            self._session.execute(
                select(_overrides)
                .where(
                    _overrides.c.tenant_id == tenant_id,
                    _overrides.c.placement_result_id == placement_result_id,
                )
                .order_by(_overrides.c.decided_at.asc(), _overrides.c.id.asc())
            )
            .mappings()
            .all()
        )
        return [row_to_placement_level_override(r) for r in rows]

    # ---- the only write --------------------------------------------------

    def add(self, override: PlacementLevelOverride) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            _overrides.insert().values(
                **placement_level_override_to_row(
                    override, tenant_id=self._tenant_id
                )
            )
        )
