from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class RetakeCompleted(DomainEvent):
    retake_assessment_id: str
    passed: bool
