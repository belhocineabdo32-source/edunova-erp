from __future__ import annotations

from sqlalchemy import insert, or_, select, update
from sqlalchemy.orm import Session

from app.domains.shared.exceptions import ConflictError
from app.domains.student.entities.guardian import Guardian
from app.domains.student.identifiers import GuardianId
from app.domains.student.repositories.guardian_repository import (
    GuardianRepository,
)
from app.infrastructure.persistence.student.guardian_mapper import (
    guardian_to_row,
    row_to_guardian,
)
from app.infrastructure.persistence.student.guardian_tables import (
    guardians_table as _guardians,
)


class SqlAlchemyGuardianRepository(GuardianRepository):
    """Tenant-scoped, version-guarded guardian repository — **ADR-037 §18.5
    table (1)**.

    - every query/write filtered by ``tenant_id`` (``_scoped``); unscoped
      writes refused (ADR-028 §9)
    - optimistic locking: ``UPDATE ... WHERE version = base`` ->
      ``ConflictError`` -> 409 (P4)
    - commit-free — the UoW owns the transaction
    - single writer: Students owns ``guardians`` and writes nothing else
      here; in particular **it never writes ``students.guardian_name`` or
      ``students.guardian_phone``** (§18.6 — no synchronisation in either
      direction)

    **No ``remove``.** §18.10 item 2: no ``DELETE`` on ``guardians``, no
    cascade from ``students``, no orphan cleanup — an unlinked guardian row
    is retained.

    **No deduplication.** ``search`` is a plain contains-match; there is no
    normalisation, no fuzzy comparison, no ranking, no "same person" rule
    and no merge. §18.10 item 1 withholds all of it, and ACT-27 field 11's
    reuse test proves reuse of a guardian **the operator selected**.
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(_guardians.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: GuardianId) -> Guardian | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(_guardians).where(_guardians.c.id == str(id))
                )
            )
            .mappings()
            .first()
        )
        return row_to_guardian(row) if row is not None else None

    def exists_by_id(self, id: GuardianId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(
        self, tenant_id: str, limit: int = 20, offset: int = 0
    ) -> list[Guardian]:
        """Browse the tenant's guardians — the ``GET /guardians`` page.

        The unfiltered read in the Students limit/offset convention
        (ADR-043 pilot pagination): newest first (``created_at`` desc,
        ``id`` asc for a stable order) with ``limit``/``offset`` as the
        statement's ``LIMIT``/``OFFSET``, so the whole tenant is never
        materialized to be sliced afterwards. Flat page — no pagination
        metadata wrapper, mirroring Students (ADR-043)."""
        rows = (
            self._session.execute(
                select(_guardians)
                .where(_guardians.c.tenant_id == tenant_id)
                .order_by(
                    _guardians.c.created_at.desc(), _guardians.c.id.asc()
                )
                .limit(limit)
                .offset(offset)
            )
            .mappings()
            .all()
        )
        return [row_to_guardian(r) for r in rows]

    def search(
        self, tenant_id: str, term: str, limit: int = 50
    ) -> list[Guardian]:
        """Guardian search-and-reuse read (§4.3 capability row).

        A case-insensitive contains-match over the three authorized search
        columns — ``full_name``, ``full_name_ar`` and ``phone`` — ordered by
        name for a stable list. Nothing more: §18.10 item 1 rules that this
        read "**may legitimately return several rows**", so there is no
        best-match ranking, no phone normalisation (a ``0555`` and a
        ``+213555`` are simply different strings here), and no collapsing of
        rows that look alike. The operator reads the list and picks.

        An empty term returns nothing rather than the whole tenant —
        ``list_by_tenant`` is the read that lists everyone, and a search box
        that silently paged the entire table would be a different feature.
        """
        needle = (term or "").strip()
        if not needle:
            return []
        pattern = f"%{needle}%"
        rows = (
            self._session.execute(
                select(_guardians)
                .where(_guardians.c.tenant_id == tenant_id)
                .where(
                    or_(
                        _guardians.c.full_name.ilike(pattern),
                        _guardians.c.full_name_ar.ilike(pattern),
                        _guardians.c.phone.ilike(pattern),
                    )
                )
                .order_by(
                    _guardians.c.full_name.asc(), _guardians.c.id.asc()
                )
                .limit(limit)
            )
            .mappings()
            .all()
        )
        return [row_to_guardian(r) for r in rows]

    # ---- writes (unscoped writes refused — ADR-028 §9) -------------------

    def add(self, guardian: Guardian) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(_guardians).values(
                **guardian_to_row(guardian, tenant_id=self._tenant_id)
            )
        )

    def update(self, guardian: Guardian) -> None:
        """Version-guarded aggregate UPDATE (P4)."""
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = guardian._base_version
        result = self._session.execute(
            self._scoped(
                update(_guardians)
                .where(_guardians.c.id == str(guardian.id))
                .where(_guardians.c.version == expected_version)
            ).values(**guardian_to_row(guardian, tenant_id=self._tenant_id))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Guardian",
                detail=(
                    f"Guardian {guardian.id} was modified by another "
                    f"transaction (expected version {expected_version})"
                ),
            )
        guardian._base_version = guardian.version
