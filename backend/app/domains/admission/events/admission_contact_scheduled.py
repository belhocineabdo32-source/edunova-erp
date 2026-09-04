from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AdmissionContactScheduled(DomainEvent):
    """ADR-033 §19.4 (Amendment A1) — v1, published post-commit by
    ``ScheduleContact`` alongside ``AdmissionRequestStatusChanged``.

    Carries the ``tenant_id``/``admission_id`` every ratified admission
    event carries, plus a reference to the appended attempt row and the
    BR-105/109 fields that describe it. No field outside the ratified
    attempt set appears here — the event reports the record, it does not
    extend it.

    ``attempted_by`` is the ambient ICurrentUser identity (empty-safe). Like
    every other admission event it has **no in-tree consumer**: the
    outbox-ready posture of §10 is unchanged (§19.4)."""

    admission_id: str
    tenant_id: str
    contact_attempt_id: str
    attempted_at: datetime
    next_follow_up_date: date
    attempted_by: str | None = None
