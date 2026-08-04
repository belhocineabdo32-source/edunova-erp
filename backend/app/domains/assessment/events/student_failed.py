from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class StudentFailed(DomainEvent):
    """ADR-034 §10 v1 — ratified payload. Published post-commit by the
    RecordResult handler when a per-student result is recorded with
    pass_fail = FAIL (ADR-034 §7). ``grade``/``score`` are the recorded
    outcome values."""

    assessment_id: str
    tenant_id: str
    program_id: str
    level_id: str
    group_id: str | None = None
    student_id: str | None = None
    grade: str | None = None
    score: Decimal | None = None