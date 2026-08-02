from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from app.domains.admission.entities.admission_note import AdmissionNote
from app.domains.admission.entities.contact_attempt import ContactAttempt
from app.domains.admission.entities.guardian import Guardian
from app.domains.admission.entities.person import Person
from app.domains.admission.events.admission_pipeline_entered import (
    AdmissionPipelineEntered,
)
from app.domains.admission.events.enrollment_requested import EnrollmentRequested
from app.domains.admission.events.parent_contact_scheduled import (
    ParentContactScheduled,
)
from app.domains.admission.events.parent_contacted import ParentContacted
from app.domains.admission.events.preliminary_registration_created import (
    PreliminaryRegistrationCreated,
)
from app.domains.admission.events.registration_cancelled import RegistrationCancelled
from app.domains.admission.events.registration_confirmed import RegistrationConfirmed
from app.domains.admission.events.registration_deferred import RegistrationDeferred
from app.domains.admission.exceptions import InvalidAdmissionStateError
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.domains.admission.value_objects.desired_level import DesiredLevel
from app.domains.admission.value_objects.desired_program import DesiredProgram
from app.domains.admission.value_objects.preferred_schedule import PreferredSchedule
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import UserId


@dataclass(kw_only=True)
class AdmissionRequest(AggregateRoot[str]):
    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    person: Person
    desired_program: DesiredProgram
    guardian: Guardian | None = None
    desired_level: DesiredLevel | None = None
    preferred_schedule: PreferredSchedule | None = None
    status: str = AdmissionStatus.NEW
    contact_attempts: list[ContactAttempt] = field(default_factory=list)
    notes: list[AdmissionNote] = field(default_factory=list)
    source: str = ""

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    @staticmethod
    def create(
        person: Person,
        desired_program: DesiredProgram,
        desired_level: DesiredLevel | None = None,
        preferred_schedule: PreferredSchedule | None = None,
        guardian: Guardian | None = None,
        source: str = "",
        request_id: str | None = None,
    ) -> AdmissionRequest:
        request = AdmissionRequest(
            id=request_id or str(uuid.uuid4()),
            person=person,
            desired_program=desired_program,
            desired_level=desired_level,
            preferred_schedule=preferred_schedule,
            guardian=guardian,
            source=source,
        )
        request.record_event(
            PreliminaryRegistrationCreated(
                aggregate_id=request.id,
                aggregate_type="AdmissionRequest",
                request_id=request.id,
                student_name=f"{person.first_name} {person.last_name}".strip(),
                program_code=desired_program.program_code,
            )
        )
        return request

    def queue(self) -> None:
        self._transition(
            target=AdmissionStatus.WAITING,
            event_factory=lambda: AdmissionPipelineEntered(
                aggregate_id=self.id,
                aggregate_type="AdmissionRequest",
                request_id=self.id,
                person_id=str(self.person.id),
            ),
        )

    def schedule_contact(
        self, scheduled_at: datetime, scheduled_by: str
    ) -> None:
        self._transition(
            target=AdmissionStatus.CONTACT_SCHEDULED,
            event_factory=lambda: ParentContactScheduled(
                aggregate_id=self.id,
                aggregate_type="AdmissionRequest",
                request_id=self.id,
                scheduled_at=scheduled_at,
                scheduled_by=scheduled_by,
            ),
        )

    def record_contact(self, result: str, contacted_by: str) -> None:
        previous = self.status
        self._transition(
            target=AdmissionStatus.CONTACTED,
            event_factory=lambda: ParentContacted(
                aggregate_id=self.id,
                aggregate_type="AdmissionRequest",
                request_id=self.id,
                result=result,
                contacted_by=contacted_by,
            ),
        )
        if previous == AdmissionStatus.CONTACT_SCHEDULED:
            attempt = ContactAttempt(
                id=uuid.uuid4(),
                attempted_at=datetime.now(),
                result=result,
                notes="",
            )
            self.contact_attempts.append(attempt)

    def confirm(self, confirmed_by: str) -> None:
        self._transition(
            target=AdmissionStatus.CONFIRMED,
            event_factory=lambda: RegistrationConfirmed(
                aggregate_id=self.id,
                aggregate_type="AdmissionRequest",
                request_id=self.id,
                confirmed_by=confirmed_by,
            ),
        )

    def defer(self, reason: str, defer_until: datetime | None = None) -> None:
        self._transition(
            target=AdmissionStatus.DEFERRED,
            event_factory=lambda: RegistrationDeferred(
                aggregate_id=self.id,
                aggregate_type="AdmissionRequest",
                request_id=self.id,
                reason=reason,
                defer_until=defer_until,
            ),
        )

    def decline(self, reason: str) -> None:
        self._transition(
            target=AdmissionStatus.DECLINED,
            event_factory=lambda: RegistrationCancelled(
                aggregate_id=self.id,
                aggregate_type="AdmissionRequest",
                request_id=self.id,
                reason=reason,
            ),
        )

    def cancel(self, reason: str) -> None:
        self._transition(
            target=AdmissionStatus.CANCELLED,
            event_factory=lambda: RegistrationCancelled(
                aggregate_id=self.id,
                aggregate_type="AdmissionRequest",
                request_id=self.id,
                reason=reason,
            ),
        )

    def requeue(self) -> None:
        self._transition(
            target=AdmissionStatus.WAITING,
            event_factory=lambda: AdmissionPipelineEntered(
                aggregate_id=self.id,
                aggregate_type="AdmissionRequest",
                request_id=self.id,
                person_id=str(self.person.id),
            ),
        )

    def reschedule(self) -> None:
        self._transition(
            target=AdmissionStatus.WAITING,
            event_factory=lambda: AdmissionPipelineEntered(
                aggregate_id=self.id,
                aggregate_type="AdmissionRequest",
                request_id=self.id,
                person_id=str(self.person.id),
            ),
        )

    def request_enrollment(
        self, enrolled_by: str, target_date: datetime | None = None
    ) -> None:
        self._transition(
            target=AdmissionStatus.ENROLLED,
            event_factory=lambda: EnrollmentRequested(
                aggregate_id=self.id,
                aggregate_type="AdmissionRequest",
                request_id=self.id,
                enrolled_by=enrolled_by,
                target_date=target_date,
            ),
        )

    def add_note(
        self, content: str, created_at: datetime, created_by: UserId | None = None
    ) -> AdmissionNote:
        note = AdmissionNote(
            id=uuid.uuid4(),
            content=content,
            audit_info=AuditInfo(created_at=created_at, created_by=created_by),
        )
        self.notes.append(note)
        return note

    def add_contact_attempt(self, attempt: ContactAttempt) -> None:
        self.contact_attempts.append(attempt)

    def _transition(
        self,
        target: str,
        event_factory: Callable[[], DomainEvent],
    ) -> None:
        if not AdmissionStatus.can_transition_to(self.status, target):
            raise InvalidAdmissionStateError(
                f"Cannot transition from {self.status} to {target}"
            )
        self.status = target
        self._increment_version()
        self.record_event(event_factory())
