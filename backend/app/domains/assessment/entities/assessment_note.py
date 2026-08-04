from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.assessment.exceptions import InvalidAssessmentConfigurationError
from app.domains.assessment.identifiers import AssessmentNoteId
from app.domains.shared.entity import Entity

_CONTENT_MAX = 2000  # ratified `assessment_notes.content` VARCHAR(2000)


@dataclass(kw_only=True)
class AssessmentNote(Entity[AssessmentNoteId]):
    """Supporting leaf entity (ADR-034 §5.4) — 1:N child of the Assessment
    aggregate with NO lifecycle semantics. Free-text follow-up bounded at
    2000 chars (ADR-034 §5.4). ``created_by`` is the ambient ICurrentUser
    identity (empty-safe — no production actor column). Ratified shape
    only: no ``category``, no ``author`` (rejected — ADR-034 §5.4; the
    island note machinery is retired). Intentionally NOT an aggregate:
    ``assessment_notes`` has no version column (ADR-034 §11)."""

    tenant_id: str
    assessment_id: str
    content: str
    created_by: str | None = None
    created_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        assessment_id: str,
        content: str,
        created_at: datetime | None = None,
        created_by: str | None = None,
    ) -> "AssessmentNote":
        if not content or not content.strip():
            raise InvalidAssessmentConfigurationError("content is required")
        if len(content) > _CONTENT_MAX:
            raise InvalidAssessmentConfigurationError(
                f"content must be at most {_CONTENT_MAX} characters"
            )
        return AssessmentNote(
            id=AssessmentNoteId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            assessment_id=assessment_id,
            content=content,
            created_by=created_by,
            created_at=created_at or datetime.now(UTC),
        )