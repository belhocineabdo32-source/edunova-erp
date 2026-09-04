from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime

from app.domains.admission.exceptions import InvalidAdmissionConfigurationError
from app.domains.admission.identifiers import AdmissionContactAttemptId
from app.domains.shared.entity import Entity

# No bound is ratified for either free-text field, so each mirrors the
# nearest ratified one rather than inventing a number: ``result`` follows
# ``admission_request_status_history.reason`` (500) — both are a short
# free-text account of one recorded act — and ``notes`` follows the ratified
# ``admission_notes.content`` bound (2000). Mirroring the bound is NOT
# absorbing the note: an admission note stays a separate row in a separate
# table with its own route (§19.9 / ACT-18 field 14).
_RESULT_MAX = 500
_NOTES_MAX = 2000


@dataclass(kw_only=True)
class AdmissionContactAttempt(Entity[AdmissionContactAttemptId]):
    """One recorded contact attempt — **ADR-033 §19.5 (Amendment A1)**,
    table ``admission_contact_attempts``.

    **The field set is BR-105 and BR-109 exactly** — ``id``, ``tenant_id``,
    ``admission_request_id``, ``attempted_at``, ``attempted_by``,
    ``result``, ``notes``, ``next_follow_up_date`` — and §19.5 states that
    no field beyond them may be invented. Nothing here is a convenience
    addition; a ninth field would be a deviation requiring an amendment.

    **Append-only.** BR-105 requires that every attempt is recorded and
    OD-1 item 5 requires that history is never silently deleted, so — as
    with ``admission_request_status_history`` — **no UPDATE and no DELETE
    path exists at any layer**: this entity has no mutators and the
    repository contract exposes neither ``update`` nor ``remove``. A
    corrected follow-up date is a NEW attempt, never a rewrite (§19.5:
    "*a changed follow-up date is a new attempt, because the history is
    append-only*").

    **An attempt is not a note** (§19.9, ACT-18 field 14). A note is
    lifecycle-neutral free text (``AdmissionNote``, §5.3); an attempt is
    structured history that also drives the lifecycle — ``ScheduleContact``
    → ``CONTACT_SCHEDULED`` and ``RecordContact`` → ``CONTACTED``. Neither
    replaces or absorbs the other, and ``notes`` here is the note *of this
    attempt*, not the request's note stream.

    Intentionally NOT an aggregate: the table has no ``version`` column —
    an append-only log cannot be concurrently modified (``admission_notes``
    leaf precedent, ADR-033 §11).

    ``result`` is nullable because §19.4 authorizes ``ScheduleContact`` to
    create an attempt record for a contact that **has not happened yet**;
    it is required by ``record()`` and absent from ``schedule()``.
    ``attempted_by`` is the ambient ICurrentUser identity (empty-safe).
    ``next_follow_up_date`` is the authoritative open follow-up date —
    §19.5 makes the attempt the source of truth and
    ``admission_requests.next_follow_up_date`` a stored projection of it
    (that projection is ACT-19, not this act).
    """

    tenant_id: str
    admission_request_id: str
    attempted_at: datetime
    attempted_by: str | None = None
    result: str | None = None
    notes: str | None = None
    next_follow_up_date: date | None = None

    @staticmethod
    def schedule(
        *,
        tenant_id: str,
        admission_request_id: str,
        next_follow_up_date: date,
        notes: str | None = None,
        attempted_at: datetime | None = None,
        attempted_by: str | None = None,
    ) -> "AdmissionContactAttempt":
        """``ScheduleContact`` — the planned attempt (ADR-033 §19.4).

        The §19.4 guard is "*a scheduled date is required*", so
        ``next_follow_up_date`` is not optional here. ``result`` is left
        NULL: the contact has not happened, and inventing a placeholder
        result would record an outcome that does not exist.

        ``attempted_at`` is when the scheduling was recorded — the field set
        is fixed at BR-105/109, so there is no separate ``scheduled_at``
        column to add and none may be invented (§19.5)."""
        if next_follow_up_date is None:
            raise InvalidAdmissionConfigurationError(
                "next_follow_up_date is required to schedule a contact"
            )
        return AdmissionContactAttempt._build(
            tenant_id=tenant_id,
            admission_request_id=admission_request_id,
            attempted_at=attempted_at,
            attempted_by=attempted_by,
            result=None,
            notes=notes,
            next_follow_up_date=next_follow_up_date,
        )

    @staticmethod
    def record(
        *,
        tenant_id: str,
        admission_request_id: str,
        result: str,
        notes: str | None = None,
        next_follow_up_date: date | None = None,
        attempted_at: datetime | None = None,
        attempted_by: str | None = None,
    ) -> "AdmissionContactAttempt":
        """``RecordContact`` — the attempt that was made (ADR-033 §19.4:
        "*records date, user, result, notes, next follow-up*").

        ``result`` is required: BR-105 records the *result* of every
        attempt, and an attempt with no outcome is not a recorded attempt.
        ``next_follow_up_date`` is optional — a contact that concludes the
        follow-up leaves none open."""
        if result is None or not result.strip():
            raise InvalidAdmissionConfigurationError("result is required")
        return AdmissionContactAttempt._build(
            tenant_id=tenant_id,
            admission_request_id=admission_request_id,
            attempted_at=attempted_at,
            attempted_by=attempted_by,
            result=result,
            notes=notes,
            next_follow_up_date=next_follow_up_date,
        )

    @staticmethod
    def _build(
        *,
        tenant_id: str,
        admission_request_id: str,
        attempted_at: datetime | None,
        attempted_by: str | None,
        result: str | None,
        notes: str | None,
        next_follow_up_date: date | None,
    ) -> "AdmissionContactAttempt":
        """Shared construction for the two authorized commands. Named
        ``schedule``/``record`` at the seam rather than ``create`` because
        those are the two commands §19.4 authorizes, and an append is the
        only authorized write."""
        if result is not None and len(result) > _RESULT_MAX:
            raise InvalidAdmissionConfigurationError(
                f"result must be at most {_RESULT_MAX} characters"
            )
        if notes is not None and len(notes) > _NOTES_MAX:
            raise InvalidAdmissionConfigurationError(
                f"notes must be at most {_NOTES_MAX} characters"
            )
        return AdmissionContactAttempt(
            id=AdmissionContactAttemptId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            admission_request_id=admission_request_id,
            attempted_at=attempted_at or datetime.now(UTC),
            attempted_by=attempted_by,
            result=result,
            notes=notes,
            next_follow_up_date=next_follow_up_date,
        )
