from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.admission.exceptions import InvalidAdmissionConfigurationError
from app.domains.admission.identifiers import AdmissionNoteId
from app.domains.shared.entity import Entity

_CONTENT_MAX = 2000  # ratified `admission_notes.content` VARCHAR(2000)


@dataclass(kw_only=True)
class AdmissionNote(Entity[AdmissionNoteId]):
    """Supporting leaf entity (ADR-033 §5.3) — 1:N child of
    AdmissionRequest with NO lifecycle semantics (the island's contact/
    recommendation pipeline is rejected — R-6). Free-text follow-up bounded
    at 2000 chars (island contract, Discovery §3.2). ``created_by`` is the
    ambient ICurrentUser identity (empty-safe — no production actor
    column). Intentionally NOT an aggregate: ``admission_notes`` has no
    version column (ADR-033 §11)."""

    tenant_id: str
    admission_request_id: str
    content: str
    created_by: str | None = None
    created_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        admission_request_id: str,
        content: str,
        created_at: datetime | None = None,
        created_by: str | None = None,
    ) -> "AdmissionNote":
        if not content or not content.strip():
            raise InvalidAdmissionConfigurationError("content is required")
        if len(content) > _CONTENT_MAX:
            raise InvalidAdmissionConfigurationError(
                f"content must be at most {_CONTENT_MAX} characters"
            )
        note = AdmissionNote(
            id=AdmissionNoteId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            admission_request_id=admission_request_id,
            content=content,
            created_by=created_by,
            created_at=created_at or datetime.now(UTC),
        )
        return note