from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.admission.entities.placement_test import PlacementTest
from app.domains.admission.identifiers import PlacementTestId
from app.domains.shared.read_repository import IReadRepository


class PlacementTestRepository(
    IReadRepository[PlacementTest, PlacementTestId], ABC
):
    """``admission_placement_tests`` contract — **ADR-033 §20.6 (Amendment
    A2) item 2**.

    Implementations must be tenant-scoped (P3 — ``_scoped()``; unscoped writes
    refused), commit-free (UoW-owned) and version-guarded (P4 — ``UPDATE ...
    WHERE version = base`` -> ``ConflictError`` -> 409). ``update`` exists
    because the aggregate has a lifecycle: ``RecordPlacementResult`` completes
    the test, and the guard is what stops two concurrent recordings from both
    believing they completed a SCHEDULED test.

    **No ``remove``.** Precedence rule 3 (§20.5): "a result already recorded is
    never deleted, whatever the flag says", and OD-1's no-silent-deletion
    invariant is explicitly not scoped to the pipeline. A test that was taken
    cannot be un-taken; ``cancel`` records that it will not be, and even that
    has no command (§20.8 releases three, and a cancel command is not one).

    Reads answer one question — what placement tests exist for *this* request.
    There is deliberately no ``list_by_program``, no ``list_by_status`` and no
    cross-request read: §20.10 item 1 keeps retake semantics undecided, and a
    "how many COMPLETED tests exist" query is the shape a retake rule would
    need."""

    @abstractmethod
    def add(self, test: PlacementTest) -> None: ...

    @abstractmethod
    def update(self, test: PlacementTest) -> None: ...

    @abstractmethod
    def list_by_request(
        self, tenant_id: str, admission_request_id: str
    ) -> list[PlacementTest]: ...
