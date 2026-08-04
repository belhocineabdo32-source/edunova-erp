from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidAssessmentStateError(DomainError):
    """Raised on an illegal lifecycle transition (ADR-034 §7 — only the
    ratified edges exist: SCHEDULED->IN_PROGRESS, IN_PROGRESS->{COMPLETED,
    SCHEDULED}, COMPLETED->{PUBLISHED, IN_PROGRESS}; PUBLISHED is terminal).
    """

    def __init__(self, message: str = "") -> None:
        super().__init__(message)
