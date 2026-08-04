from __future__ import annotations

from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.domains.admission.entities.admission_note import AdmissionNote
from app.domains.admission.identifiers import AdmissionNoteId
from app.domains.admission.repositories import AdmissionNoteRepository
from app.infrastructure.persistence.admission.admission_note_mapper import (
    admission_note_to_row,
    row_to_admission_note,
)
from app.infrastructure.persistence.admission.admission_notes_table import (
    admission_notes_table,
)


class SqlAlchemyAdmissionNoteRepository(AdmissionNoteRepository):
    """Tenant-scoped AdmissionNote repository (ADR-033 §5.3/§11, P3).

    Supporting leaf: tenant-scoped, commit-free, delete-safe (empty
    reference inventory). ``admission_notes`` has no version column
    (ADR-033 §11) — no optimistic locking."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(admission_notes_table.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: AdmissionNoteId) -> AdmissionNote | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(admission_notes_table).where(
                        admission_notes_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_admission_note(row) if row else None

    def exists_by_id(self, id: AdmissionNoteId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_request(
        self, tenant_id: str, admission_request_id: str
    ) -> list[AdmissionNote]:
        rows = (
            self._session.execute(
                select(admission_notes_table)
                .where(
                    admission_notes_table.c.tenant_id == tenant_id,
                    admission_notes_table.c.admission_request_id
                    == admission_request_id,
                )
                .order_by(admission_notes_table.c.created_at.asc())
            )
            .mappings()
            .all()
        )
        return [row_to_admission_note(r) for r in rows]

    # ---- writes ----------------------------------------------------------

    def add(self, note: AdmissionNote) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(admission_notes_table).values(
                **admission_note_to_row(note, tenant_id=self._tenant_id)
            )
        )

    def remove(self, note: AdmissionNote) -> None:
        """Leaf delete (ADR-033 §5.5) — ``admission_notes`` has an empty
        reference inventory; no cascade in the DDD layer."""
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        self._session.execute(
            self._scoped(
                delete(admission_notes_table).where(
                    admission_notes_table.c.id == str(note.id)
                )
            )
        )