from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime

from app.domains.admission.events.placement_test_completed import (
    PlacementTestCompleted,
)
from app.domains.admission.events.placement_test_scheduled import (
    PlacementTestScheduled,
)
from app.domains.admission.exceptions import (
    InvalidAdmissionConfigurationError,
    InvalidAdmissionStateError,
)
from app.domains.admission.identifiers import PlacementTestId
from app.domains.admission.value_objects.placement_test_status import (
    PlacementTestStatus,
)
from app.domains.shared.aggregate_root import AggregateRoot


@dataclass(kw_only=True)
class PlacementTest(AggregateRoot[PlacementTestId]):
    """One placement test, taken against one admission request — **ADR-033
    §20.6 (Amendment A2) item 2**, table ``admission_placement_tests``.

    The aggregate of ACT-24. It records **that a placement test happened**,
    nothing about how it was marked: §20.6 rules that the recommended level is
    entered as a human judgment and that "no derivation logic may be written —
    not a band table, not a threshold constant, not a mapping function, not a
    default". So this class holds no score, no band, no grade, no threshold and
    no mapping, and none may be added.

    **The applicant is reached, never copied.** ``admission_request_id`` is the
    only anchor to the person (R-4, capture-only): no applicant name, no phone
    and no guardian field appears here or on any placement table. A caller who
    wants the applicant reads the request.

    ``requires_flag_at_scheduling`` is §20.5 precedence rule 2 made durable —
    the value of ``programs.requires_placement_test`` that was **actually used**
    when this test was scheduled, recorded rather than re-derived. Flipping the
    program flag tomorrow must not retro-explain a test scheduled today, which
    is the whole reason the column exists rather than a join.

    ``program_id`` names the program whose flag was evaluated. It is resolved
    server-side from the request, so it is this test's own input rather than a
    client claim.

    **Three states, linear, no branch** (§20.6): SCHEDULED -> COMPLETED, or
    SCHEDULED -> CANCELLED, and nothing else. ``complete`` is reached only by
    ``RecordPlacementResult``; there is no re-open edge and no ``retake``
    (forbidden vocabulary, §20.8; semantics NOT_DECIDED, §20.10).

    **Completing changes no enrollment.** ACT-24 field 12 requires that a
    result never automatically mutates enrollment, so this aggregate holds no
    enrollment reference, writes none, and publishes an event with no in-tree
    consumer. The recommended level it leads to is advisory: applying it is a
    separate, deliberate human act in the domain that owns enrollment.

    ``scheduled_date`` is nullable because §20.6 says so — a test may be
    recorded as required before a date is agreed. No default is invented, and
    nothing schedules itself.
    """

    tenant_id: str
    admission_request_id: str
    program_id: str
    requires_flag_at_scheduling: bool
    status: PlacementTestStatus = PlacementTestStatus.SCHEDULED
    scheduled_date: date | None = None
    created_by: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def schedule(
        *,
        tenant_id: str,
        admission_request_id: str,
        program_id: str,
        requires_flag_at_scheduling: bool,
        scheduled_date: date | None = None,
        created_by: str | None = None,
        test_id: PlacementTestId | None = None,
    ) -> "PlacementTest":
        """``SchedulePlacementTest`` (§20.8 — released command name).

        Guards are the minimum the ratified column set implies: a test must
        belong to a tenant, answer for a request, and name the program whose
        flag was evaluated. Nothing validates *whether* a test was warranted —
        §20.10 leaves per-level flags and placement for an already-enrolled
        student NOT_DECIDED, and ACT-25 owns the confirmation gate. Scheduling
        a test for a program whose flag is false is therefore permitted and
        recorded honestly as ``requires_flag_at_scheduling=False``.
        """
        if not tenant_id or not tenant_id.strip():
            raise InvalidAdmissionConfigurationError("tenant_id is required")
        if not admission_request_id or not admission_request_id.strip():
            raise InvalidAdmissionConfigurationError(
                "admission_request_id is required"
            )
        if not program_id or not program_id.strip():
            raise InvalidAdmissionConfigurationError("program_id is required")
        if not isinstance(requires_flag_at_scheduling, bool):
            # Recorded, not re-derived (§20.5 rule 2): a missing flag value
            # would have to be guessed later, and guessing is derivation.
            raise InvalidAdmissionConfigurationError(
                "requires_flag_at_scheduling must be a boolean"
            )
        now = datetime.now(UTC)
        test = PlacementTest(
            id=test_id or PlacementTestId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            admission_request_id=admission_request_id,
            program_id=program_id,
            requires_flag_at_scheduling=requires_flag_at_scheduling,
            status=PlacementTestStatus.SCHEDULED,
            scheduled_date=scheduled_date,
            created_by=created_by,
            created_at=now,
            updated_at=now,
        )
        test.record_event(
            PlacementTestScheduled(
                aggregate_id=str(test.id),
                aggregate_type="PlacementTest",
                placement_test_id=str(test.id),
                tenant_id=tenant_id,
                admission_request_id=admission_request_id,
                program_id=program_id,
                requires_flag_at_scheduling=requires_flag_at_scheduling,
                scheduled_date=scheduled_date,
            )
        )
        return test

    def complete(self, *, completed_at: datetime | None = None) -> None:
        """SCHEDULED -> COMPLETED, driven by ``RecordPlacementResult``.

        The only transition a result causes. It marks that a result was
        recorded — not that the applicant passed, was placed, or became
        enrollable. A test already COMPLETED or CANCELLED raises
        ``InvalidAdmissionStateError``, which the application layer maps to
        CONFLICT -> **409**: §20.6's "three states, linear, no branch" leaves
        no edge out of a terminal state, and the at-most-one-result rule
        (``uq_placement_result_per_test``) depends on this guard holding.
        """
        if self.status is not PlacementTestStatus.SCHEDULED:
            raise InvalidAdmissionStateError(
                f"Cannot complete a placement test in status "
                f"{self.status.value}"
            )
        self.status = PlacementTestStatus.COMPLETED
        self._increment_version()
        self.updated_at = completed_at or datetime.now(UTC)
        self.record_event(
            PlacementTestCompleted(
                aggregate_id=str(self.id),
                aggregate_type="PlacementTest",
                placement_test_id=str(self.id),
                tenant_id=self.tenant_id,
                admission_request_id=self.admission_request_id,
                completed_at=self.updated_at,
            )
        )

    def cancel(self) -> None:
        """SCHEDULED -> CANCELLED (§20.6, third label).

        Terminal and eventless: §20.8 releases three events and a cancellation
        is not among them, so nothing is published.

        **Deliberately unreachable from the API.** §20.8 releases exactly three
        commands, and a cancel command is not one of them, so ACT-24 writes no
        ``CancelPlacementTest`` command, no handler and no route — inventing a
        fourth command name is precisely what the released-list-is-complete
        rule forbids. The transition lives here because the label is ratified
        and because CANCELLED must be modelled as *not* COMPLETED: §20.7 makes
        that distinction load-bearing for ACT-25's gate, which a cancelled test
        does not satisfy. Whether a cancelled test may be superseded is
        NOT_DECIDED (§20.10 item 1), so nothing here supersedes anything.
        """
        if self.status is not PlacementTestStatus.SCHEDULED:
            raise InvalidAdmissionStateError(
                f"Cannot cancel a placement test in status {self.status.value}"
            )
        self.status = PlacementTestStatus.CANCELLED
        self._increment_version()
        self.updated_at = datetime.now(UTC)
