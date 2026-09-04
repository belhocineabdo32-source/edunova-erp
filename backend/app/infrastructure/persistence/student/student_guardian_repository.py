from __future__ import annotations

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.shared.exceptions import ConflictError
from app.domains.student.entities.student_guardian import StudentGuardian
from app.domains.student.identifiers import StudentGuardianId
from app.domains.student.repositories.student_guardian_repository import (
    StudentGuardianRepository,
)
from app.infrastructure.persistence.student.guardian_tables import (
    student_guardians_table as _links,
)
from app.infrastructure.persistence.student.student_guardian_mapper import (
    row_to_student_guardian,
    student_guardian_to_row,
)


class SqlAlchemyStudentGuardianRepository(StudentGuardianRepository):
    """Tenant-scoped, version-guarded link repository — **ADR-037 §18.5
    table (2)**.

    Reads answer both directions (§18.2 ruling 2 — both must be
    representable), the pair probe backs the 409 that
    ``uq_student_guardian_pair`` dual-enforces, and
    ``list_sibling_student_ids`` is the §18.6 derivation.

    **``remove`` is a physical DELETE, and it is the only one this
    amendment authorizes** (§18.5). It removes an association, never a
    person: no ``guardians`` row is touched, and §18.10 item 2 forbids
    touching one. Soft delete is unavailable by ADR-028 P4 (no
    ``deleted_at``/``was_deleted``).

    Cross-tenant links are impossible by construction: every read and write
    here is ``_scoped()``, and the application layer resolves both sides
    through their own tenant-scoped repositories before linking (§18.9).
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(_links.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: StudentGuardianId) -> StudentGuardian | None:
        row = (
            self._session.execute(
                self._scoped(select(_links).where(_links.c.id == str(id)))
            )
            .mappings()
            .first()
        )
        return row_to_student_guardian(row) if row is not None else None

    def exists_by_id(self, id: StudentGuardianId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_student(
        self, tenant_id: str, student_id: str
    ) -> list[StudentGuardian]:
        """This student's guardians. Oldest first, ``id`` as the
        deterministic tie-break — **not** a priority order: §18.10 item 4
        leaves a primary guardian and an emergency contact undecided, so
        position in this list means nothing."""
        rows = (
            self._session.execute(
                select(_links)
                .where(
                    _links.c.tenant_id == tenant_id,
                    _links.c.student_id == student_id,
                )
                .order_by(_links.c.created_at.asc(), _links.c.id.asc())
            )
            .mappings()
            .all()
        )
        return [row_to_student_guardian(r) for r in rows]

    def list_by_guardian(
        self, tenant_id: str, guardian_id: str
    ) -> list[StudentGuardian]:
        """The students this guardian stands for — the other direction,
        which a ``parent_id`` column could not have expressed (§18.6)."""
        rows = (
            self._session.execute(
                select(_links)
                .where(
                    _links.c.tenant_id == tenant_id,
                    _links.c.guardian_id == guardian_id,
                )
                .order_by(_links.c.created_at.asc(), _links.c.id.asc())
            )
            .mappings()
            .all()
        )
        return [row_to_student_guardian(r) for r in rows]

    def find_by_pair(
        self, tenant_id: str, student_id: str, guardian_id: str
    ) -> StudentGuardian | None:
        row = (
            self._session.execute(
                select(_links).where(
                    _links.c.tenant_id == tenant_id,
                    _links.c.student_id == student_id,
                    _links.c.guardian_id == guardian_id,
                )
            )
            .mappings()
            .first()
        )
        return row_to_student_guardian(row) if row is not None else None

    def list_sibling_student_ids(
        self, tenant_id: str, student_id: str
    ) -> list[str]:
        """Sibling derivation — **ADR-037 §18.6**: "the students sharing a
        ``guardian_id`` within the tenant".

        A self-join on ``guardian_id`` inside one tenant, the subject
        student excluded, distinct student ids out. That is the whole
        implementation, and the shape is the ruling: no ``Sibling`` entity
        is constructed, no ``siblings`` table is read, no ``family_id``
        exists to group by, no count is stored or cached, and nothing
        financial is derived from the answer (§18.7 — OD-8 holds every
        financial consequence of a structural relationship open, and
        §16.2's blockers 2, 3 and 4 stand).

        Two students who share *either* guardian are siblings by this read;
        half-siblings sharing one parent therefore appear, and no rule here
        distinguishes them — no source provides one.
        """
        subject = _links.alias("subject")
        sibling = _links.alias("sibling")
        rows = self._session.execute(
            select(sibling.c.student_id)
            .distinct()
            .select_from(
                subject.join(
                    sibling,
                    (sibling.c.guardian_id == subject.c.guardian_id)
                    & (sibling.c.tenant_id == subject.c.tenant_id),
                )
            )
            .where(
                subject.c.tenant_id == tenant_id,
                subject.c.student_id == student_id,
                sibling.c.student_id != student_id,
            )
            .order_by(sibling.c.student_id.asc())
        ).all()
        return [r[0] for r in rows]

    # ---- writes (unscoped writes refused — ADR-028 §9) -------------------

    def add(self, link: StudentGuardian) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(_links).values(
                **student_guardian_to_row(link, tenant_id=self._tenant_id)
            )
        )

    def update(self, link: StudentGuardian) -> None:
        """Version-guarded UPDATE (P4) — the ``relationship`` correction of
        §18.5."""
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = link._base_version
        result = self._session.execute(
            self._scoped(
                update(_links)
                .where(_links.c.id == str(link.id))
                .where(_links.c.version == expected_version)
            ).values(
                **student_guardian_to_row(link, tenant_id=self._tenant_id)
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="StudentGuardian",
                detail=(
                    f"The guardian link {link.id} was modified by another "
                    f"operation (expected version {expected_version})"
                ),
            )
        link._base_version = link.version

    def remove(self, link: StudentGuardian) -> None:
        """Physical DELETE of the link row — §18.5, the only physical delete
        this amendment authorizes.

        Version-guarded like the UPDATE: the row carries a ``version``, so a
        concurrent relationship correction and an unlink racing on the same
        pair must not both believe they won. A vanished or bumped row is a
        409, exactly as elsewhere (P4).

        The ``guardians`` row is untouched here, and there is no cascade
        anywhere that would reach one (§18.10 item 2).
        """
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        expected_version = link._base_version
        result = self._session.execute(
            self._scoped(
                delete(_links)
                .where(_links.c.id == str(link.id))
                .where(_links.c.version == expected_version)
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="StudentGuardian",
                detail=(
                    f"The guardian link {link.id} was modified by another "
                    f"operation (expected version {expected_version})"
                ),
            )
