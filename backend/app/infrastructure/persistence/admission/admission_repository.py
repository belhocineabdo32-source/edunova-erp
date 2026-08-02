from __future__ import annotations

from uuid import uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.repositories import AdmissionRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.admission.admission_mapper import (
    contact_attempt_to_row,
    note_to_row,
    request_to_row,
    row_to_contact_attempt,
    row_to_note,
    row_to_request,
)
from app.infrastructure.persistence.admission.admission_table import (
    admission_note_table,
    admission_request_table,
    contact_attempt_table,
)


class SqlAlchemyAdmissionRepository(AdmissionRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def next_id(self) -> str:
        return str(uuid4())

    def add(self, request: AdmissionRequest) -> None:
        self._session.execute(
            insert(admission_request_table).values(**request_to_row(request))
        )
        self._save_children(request)

    def get_by_id(self, request_id: str) -> AdmissionRequest | None:
        request_row = self._session.execute(
            select(admission_request_table).where(admission_request_table.c.id == request_id)
        ).mappings().one_or_none()
        if request_row is None:
            return None

        request_obj = row_to_request(request_row)

        attempt_rows = self._session.execute(
            select(contact_attempt_table)
            .where(contact_attempt_table.c.admission_request_id == request_id)
            .order_by(contact_attempt_table.c.attempted_at)
        ).mappings().all()
        for r in attempt_rows:
            request_obj.contact_attempts.append(row_to_contact_attempt(r))

        note_rows = self._session.execute(
            select(admission_note_table)
            .where(admission_note_table.c.admission_request_id == request_id)
            .order_by(admission_note_table.c.created_at)
        ).mappings().all()
        for r in note_rows:
            request_obj.notes.append(row_to_note(r))

        return request_obj

    def exists_by_id(self, id: str) -> bool:
        result = self._session.execute(
            select(admission_request_table.c.id).where(admission_request_table.c.id == id)
        ).first()
        return result is not None

    def update(self, request: AdmissionRequest) -> None:
        expected_version = request._base_token.version
        result = self._session.execute(
            update(admission_request_table)
            .where(admission_request_table.c.id == request.id)
            .where(admission_request_table.c.version == expected_version)
            .values(**request_to_row(request))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="AdmissionRequest",
                detail=f"Admission request {request.id} was modified by another transaction",
            )

        self._delete_children(request.id)
        self._save_children(request)

    def list_by_status(self, status: str) -> list[AdmissionRequest]:
        rows = self._session.execute(
            select(admission_request_table)
            .where(admission_request_table.c.status == status)
            .order_by(admission_request_table.c.created_at)
        ).mappings().all()
        return [row_to_request(r) for r in rows]

    def exists_by_person_email(self, email: str) -> bool:
        result = self._session.execute(
            select(admission_request_table.c.id)
            .where(admission_request_table.c.person_email == email)
        ).first()
        return result is not None

    def list_all(self) -> list[AdmissionRequest]:
        rows = self._session.execute(
            select(admission_request_table).order_by(admission_request_table.c.created_at)
        ).mappings().all()
        return [row_to_request(r) for r in rows]

    def get(self, object_id: str) -> AdmissionRequest | None:
        return self.get_by_id(object_id)

    def remove(self, obj: AdmissionRequest) -> None:
        self._delete_children(obj.id)
        self._session.execute(
            delete(admission_request_table).where(admission_request_table.c.id == obj.id)
        )

    def exists(self, **filters: object) -> bool:
        query = select(admission_request_table.c.id)
        for key, value in filters.items():
            column = getattr(admission_request_table.c, key, None)
            if column is not None:
                query = query.where(column == value)
            else:
                msg = f"Unknown filter column: {key}"
                raise ValueError(msg)
        result = self._session.execute(query).first()
        return result is not None

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _save_children(self, request: AdmissionRequest) -> None:
        for attempt in request.contact_attempts:
            self._session.execute(
                insert(contact_attempt_table).values(**contact_attempt_to_row(attempt, request.id))
            )
        for note in request.notes:
            self._session.execute(
                insert(admission_note_table).values(**note_to_row(note, request.id))
            )

    def _delete_children(self, request_id: str) -> None:
        self._session.execute(
            delete(contact_attempt_table).where(contact_attempt_table.c.admission_request_id == request_id)
        )
        self._session.execute(
            delete(admission_note_table).where(admission_note_table.c.admission_request_id == request_id)
        )
