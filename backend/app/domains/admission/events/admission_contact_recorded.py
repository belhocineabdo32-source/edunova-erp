from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AdmissionContactRecorded(DomainEvent):
    """ADR-033 §19.4 (Amendment A1) — v1, published post-commit by
    ``RecordContact`` alongside ``AdmissionRequestStatusChanged``.

    Carries the ``tenant_id``/``admission_id`` every ratified admission
    event carries, plus a reference to the appended attempt row and the
    BR-105/109 fields that describe it. ``notes`` is deliberately absent:
    the free text lives on the attempt row, and an event is a notification
    that one was appended, not a copy of it.

    ``next_follow_up_date`` is optional — a contact that concludes the
    follow-up leaves none open. Like every other admission event this has
    **no in-tree consumer** (§19.4)."""

    admission_id: str
    tenant_id: str
    contact_attempt_id: str
    attempted_at: datetime
    result: str
    attempted_by: str | None = None
    next_follow_up_date: date | None = None
