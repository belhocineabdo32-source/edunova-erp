from __future__ import annotations

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.domains.admission.entities.placement_test import PlacementTest
from app.domains.admission.identifiers import PlacementTestId
from app.domains.admission.repositories import PlacementTestRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.admission.admission_placement_tests_table import (  # noqa: E501
    admission_placement_tests_table as _tests,
)
from app.infrastructure.persistence.admission.placement_test_mapper import (
    placement_test_to_row,
    row_to_placement_test,
)


class SqlAlchemyPlacementTestRepository(PlacementTestRepository):
    """Tenant-scoped, version-guarded placement-test repository — ADR-033 §20.6
    (Amendment A2) item 2.

    Two writes: ``add`` (INSERT) and ``update`` (version-guarded UPDATE, used by
    ``RecordPlacementResult`` to complete the test). **No ``remove``** — §20.5
    rule 3 keeps a placement record forever, "whatever the flag says", and OD-1's
    no-silent-deletion invariant is explicitly not scoped to the pipeline.

    The version guard is what makes "at most one result per test" hold under
    concurrency together with ``uq_placement_result_per_test``: two simultaneous
    recordings both read the test at version 1, both try to complete it, and the
    second UPDATE matches no row -> ``ConflictError`` -> 409.

    Reads stay legal without a tenant scope (P3); writes refuse an unscoped
    repository (ADR-028 §9). Commit-free — the UoW owns the transaction."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(_tests.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: PlacementTestId) -> PlacementTest | None:
        row = (
            self._session.execute(
                self._scoped(select(_tests).where(_tests.c.id == str(id)))
            )
            .mappings()
            .first()
        )
        return row_to_placement_test(row) if row else None

    def exists_by_id(self, id: PlacementTestId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_request(
        self, tenant_id: str, admission_request_id: str
    ) -> list[PlacementTest]:
        """Every placement test scheduled for one request, oldest first.

        Ordered ``created_at`` asc with ``id`` asc as the deterministic
        tie-break. Oldest-first, like every other admission history read: a
        cancelled or superseded test stays visible instead of being hidden
        behind the newest one. Nothing here picks a "current" test — choosing
        among several is a retake rule, and §20.10 item 1 leaves retake
        semantics undecided."""
        rows = (
            self._session.execute(
                select(_tests)
                .where(
                    _tests.c.tenant_id == tenant_id,
                    _tests.c.admission_request_id == admission_request_id,
                )
                .order_by(_tests.c.created_at.asc(), _tests.c.id.asc())
            )
            .mappings()
            .all()
        )
        return [row_to_placement_test(r) for r in rows]

    # ---- writes ----------------------------------------------------------

    def add(self, test: PlacementTest) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            _tests.insert().values(
                **placement_test_to_row(test, tenant_id=self._tenant_id)
            )
        )

    def update(self, test: PlacementTest) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = test._base_version
        result = self._session.execute(
            self._scoped(
                update(_tests)
                .where(_tests.c.id == str(test.id))
                .where(_tests.c.version == expected_version)
            ).values(**placement_test_to_row(test, tenant_id=self._tenant_id))
        )
        if result.rowcount == 0:
            raise ConflictError(
                entity_type="PlacementTest",
                detail=(
                    "The placement test was modified by another operation "
                    "(expected version "
                    f"{expected_version})"
                ),
            )
        test._base_version = test.version
