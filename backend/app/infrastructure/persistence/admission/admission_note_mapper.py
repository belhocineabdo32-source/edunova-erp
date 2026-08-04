from __future__ import annotations

from app.domains.admission.entities.admission_note import AdmissionNote
from app.domains.admission.identifiers import AdmissionNoteId


def row_to_admission_note(row) -> AdmissionNote:
    return AdmissionNote(
        id=AdmissionNoteId(row["id"]),
        tenant_id=row["tenant_id"],
        admission_request_id=row["admission_request_id"],
        content=row["content"],
        created_by=row["created_by"],
        created_at=row["created_at"],
    )


def admission_note_to_row(note: AdmissionNote, *, tenant_id: str) -> dict:
    """Zero-translation mapper (ADR-033 §12) — the note's tenant is written
    from the aggregate's tenant."""
    return {
        "id": str(note.id),
        "tenant_id": tenant_id,
        "admission_request_id": note.admission_request_id,
        "content": note.content,
        "created_by": note.created_by,
        "created_at": note.created_at,
    }