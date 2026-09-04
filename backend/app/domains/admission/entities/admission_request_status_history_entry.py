from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.admission.exceptions import InvalidAdmissionConfigurationError
from app.domains.admission.identifiers import AdmissionRequestStatusHistoryEntryId
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.domains.shared.entity import Entity

_REASON_MAX = 500  # ratified `admission_request_status_history.reason`


@dataclass(kw_only=True)
class AdmissionRequestStatusHistoryEntry(Entity[AdmissionRequestStatusHistoryEntryId]):
    """Permanent record of one lifecycle transition — **ADR-033 §19.5
    (Amendment A1)**, table ``admission_request_status_history``.

    **Append-only.** OD-1 item 5 requires that waiting, deferred and
    declined applicants remain in history and that history is never
    silently deleted, so **no UPDATE and no DELETE path exists at any
    layer**: this entity has no mutators, and the repository contract
    exposes neither ``update`` nor ``remove``. A correction is a new
    transition, never a rewrite of an old one.

    Intentionally NOT an aggregate: the table has no ``version`` column —
    an append-only log cannot be concurrently modified (``admission_notes``
    leaf precedent, ADR-033 §11).

    ``from_status`` is ``None`` only for the creation record of a request
    that had no prior state; ACT-17 writes it for transitions only, so it
    is always populated in practice. ``changed_by`` is the ambient
    ICurrentUser identity (empty-safe).
    """

    tenant_id: str
    admission_request_id: str
    from_status: AdmissionStatus | None
    to_status: AdmissionStatus
    changed_at: datetime
    changed_by: str | None = None
    reason: str | None = None

    @staticmethod
    def record(
        *,
        tenant_id: str,
        admission_request_id: str,
        from_status: AdmissionStatus | None,
        to_status: AdmissionStatus,
        changed_at: datetime | None = None,
        changed_by: str | None = None,
        reason: str | None = None,
    ) -> "AdmissionRequestStatusHistoryEntry":
        """Build one immutable history record. Named ``record`` rather than
        ``create`` because the only authorized write is an append."""
        if reason is not None and len(reason) > _REASON_MAX:
            raise InvalidAdmissionConfigurationError(
                f"reason must be at most {_REASON_MAX} characters"
            )
        return AdmissionRequestStatusHistoryEntry(
            id=AdmissionRequestStatusHistoryEntryId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            admission_request_id=admission_request_id,
            from_status=from_status,
            to_status=to_status,
            changed_at=changed_at or datetime.now(UTC),
            changed_by=changed_by,
            reason=reason,
        )
