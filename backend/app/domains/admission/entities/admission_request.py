from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.admission.entities.admission_note import AdmissionNote
from app.domains.admission.events.admission_request_cancelled import (
    AdmissionRequestCancelled,
)
from app.domains.admission.events.admission_request_created import (
    AdmissionRequestCreated,
)
from app.domains.admission.events.enrollment_requested import EnrollmentRequested
from app.domains.admission.exceptions import InvalidAdmissionStateError
from app.domains.admission.identifiers import AdmissionRequestId
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.domains.admission.value_objects.applicant import Applicant
from app.domains.admission.value_objects.guardian_data import GuardianData
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.domain_event import DomainEvent


@dataclass(kw_only=True)
class AdmissionRequest(AggregateRoot[AdmissionRequestId]):
    """Production-aligned AdmissionRequest aggregate (ADR-033 §5.2) — 1:1
    with the new ``admission_requests`` table.

    Tenant-by-construction (R-1): ``tenant_id`` on every row. Program/Level
    are REFERENCE IDENTITY only (``program_id`` -> ``programs.id``,
    ``level_id`` -> ``levels.id`` — R-2; no snapshots, no duplicated
    vocabulary). Applicant/guardian are embedded VOs shaped to the
    production ``students`` columns (R-4 — no Person/Guardian entities).
    ``student_id`` is empty-safe — captured when the applicant already
    exists as a student or at enrollment confirmation (ADR-033 §8).

    Lifecycle (ADR-033 §7): NEW -> ENROLLED (terminal, ONLY on confirmed
    enrollment intake) | NEW -> CANCELLED (terminal). No other states.
    """

    tenant_id: str
    applicant: Applicant
    program_id: str
    level_id: str
    status: AdmissionStatus = AdmissionStatus.NEW
    guardian: GuardianData | None = None
    student_id: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        applicant: Applicant,
        program_id: str,
        level_id: str,
        guardian: GuardianData | None = None,
        student_id: str | None = None,
        request_id: AdmissionRequestId | None = None,
    ) -> "AdmissionRequest":
        """Create a NEW admission request (CreateAdmissionRequest).

        Program/level same-tenant existence probes happen at the
        application layer (``_AdmissionReferenceValidator``, ADR-033 §5.4 —
        parity 404). The status is NEW by construction; no transitions
        happen here."""
        now = datetime.now(UTC)
        request = AdmissionRequest(
            id=request_id or AdmissionRequestId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            applicant=applicant,
            program_id=program_id,
            level_id=level_id,
            guardian=guardian,
            student_id=student_id,
            created_at=now,
            updated_at=now,
        )
        request.record_event(
            AdmissionRequestCreated(
                aggregate_id=str(request.id),
                aggregate_type="AdmissionRequest",
                admission_id=str(request.id),
                tenant_id=tenant_id,
                program_id=program_id,
                level_id=level_id,
                first_name=applicant.first_name,
                last_name=applicant.last_name,
                email=applicant.email,
                phone=applicant.phone,
                guardian_name=guardian.guardian_name if guardian else None,
                guardian_phone=guardian.guardian_phone if guardian else None,
                student_id=student_id,
            )
        )
        return request

    def cancel(self, cancelled_by: str | None = None) -> None:
        """NEW -> CANCELLED (terminal, ADR-033 §7). The only non-intake
        exit; carries no invented process (no deferral/decline/requeue)."""
        self._transition(
            target=AdmissionStatus.CANCELLED,
            event_factory=lambda: AdmissionRequestCancelled(
                aggregate_id=str(self.id),
                aggregate_type="AdmissionRequest",
                admission_id=str(self.id),
                tenant_id=self.tenant_id,
                cancelled_by=cancelled_by,
            ),
        )

    def request_enrollment(
        self,
        *,
        student_id: str,
        enrollment_id: str,
        enrolled_by: str | None = None,
    ) -> None:
        """NEW -> ENROLLED (TERMINAL — ADR-033 §7/§8).

        Fires ONLY on confirmed enrollment intake: the handler probes the
        enrollment row (exists + same-tenant + student/program/level match)
        BEFORE invoking this transition — there is no dead ENROLLED (R-3).
        ``student_id`` is the produced link captured at confirmation (ADR-033
        §8 — ``request.student_id`` is set from the enrollment row); the
        Enrollment BC owns the enrollment row (Admission never writes it).
        """
        self.student_id = student_id
        self._transition(
            target=AdmissionStatus.ENROLLED,
            event_factory=lambda: EnrollmentRequested(
                aggregate_id=str(self.id),
                aggregate_type="AdmissionRequest",
                admission_id=str(self.id),
                tenant_id=self.tenant_id,
                program_id=self.program_id,
                level_id=self.level_id,
                student_id=student_id,
                enrollment_id=enrollment_id,
                first_name=self.applicant.first_name,
                last_name=self.applicant.last_name,
                email=self.applicant.email,
                phone=self.applicant.phone,
                guardian_name=(
                    self.guardian.guardian_name if self.guardian else None
                ),
                guardian_phone=(
                    self.guardian.guardian_phone if self.guardian else None
                ),
            ),
        )

    def add_note(
        self,
        content: str,
        created_at: datetime | None = None,
        created_by: str | None = None,
    ) -> AdmissionNote:
        """Attach a lifecycle-neutral note (ADR-033 §7 AddAdmissionNote —
        no status change, no event in the ratified catalog)."""
        return AdmissionNote.create(
            tenant_id=self.tenant_id,
            admission_request_id=str(self.id),
            content=content,
            created_at=created_at,
            created_by=created_by,
        )

    def _transition(
        self,
        target: AdmissionStatus,
        event_factory: Callable[[], DomainEvent],
    ) -> None:
        if not self.status.can_transition_to(target):
            raise InvalidAdmissionStateError(
                f"Cannot transition from {self.status.value} to {target.value}"
            )
        self.status = target
        self._increment_version()
        self.updated_at = datetime.now(UTC)
        self.record_event(event_factory())