from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.admission.entities.placement_level_override import (
    PlacementLevelOverride,
)
from app.domains.admission.identifiers import PlacementLevelOverrideId
from app.domains.shared.read_repository import IReadRepository


class PlacementLevelOverrideRepository(
    IReadRepository[PlacementLevelOverride, PlacementLevelOverrideId], ABC
):
    """``admission_placement_level_overrides`` contract — **ADR-033 §20.6
    (Amendment A2) item 4**, append-only.

    §20.6 states the rule for this table in one line — "**No UPDATE and no
    DELETE path may exist at any layer**" — and this interface is the layer
    where it becomes unwritable: ``add`` and reads, no ``update``, no
    ``remove``. A changed mind is a NEW row, appended beside the previous one,
    and §20.10 item 5 leaves it undecided whether that second override is a
    legitimate operation, so nothing above may present it as one.

    Un-versioned: the table has no ``version`` column, because an append-only
    log is never concurrently modified (the ``admission_notes`` /
    ``admission_management_decisions`` leaf precedent).

    Reads are scoped to one result. There is no cross-result read and no
    "current effective level" projection — computing which of N overrides wins
    is a derivation, and §20.6 forbids derivation logic of every kind. The list
    comes back oldest first so a human reads the trail in the order it
    happened."""

    @abstractmethod
    def add(self, override: PlacementLevelOverride) -> None: ...

    @abstractmethod
    def list_by_result(
        self, tenant_id: str, placement_result_id: str
    ) -> list[PlacementLevelOverride]: ...
