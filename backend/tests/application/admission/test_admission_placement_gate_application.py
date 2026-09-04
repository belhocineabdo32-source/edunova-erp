"""ACT-25 — the placement gate on admission confirmation.

Authority: **ADR-033 §20.7 (Amendment A2)**, with the precedence rules of §20.5.
BR-005 — "admission cannot be approved until placement has been completed when
required" — is a **precondition on ``ConfirmAdmissionRequest``**, not a new
pipeline state and not a new edge in §19.4's matrix.

Everything this module asserts is observable state, never handler shape:

* **the gate fires** where the Program flag is on and the Admission record does
  not satisfy it — ``INVALID_STATE`` -> 422, with a message that names the
  missing placement rather than saying "not allowed" (§20.7);
* **the gate is silent** where the flag is off, however many placement records
  exist (§20.5 rule 4 — "neither overrides the other");
* **the gate blocks, it never auto-creates** — a refusal leaves both placement
  tables byte-identical, so nothing satisfies itself (ACT-25 field 14), and the
  request's ``version``, its status history and its event stream are untouched;
* **``SCHEDULED`` does not satisfy and ``CANCELLED`` does not satisfy** (§20.7);
  neither does a ``COMPLETED`` test whose result was never recorded;
* **§19.4's matrix is unchanged** — every legal edge still runs, no illegal edge
  becomes legal, and where the matrix has no CONFIRMED edge at all the gate
  abstains so the CONFLICT -> 409 is still the matrix's answer;
* **tenant isolation** — one school's placement record cannot release another
  school's request, and a foreign program is a 404 rather than an open gate.

Two things are deliberately *not* here. Nothing reads
``requires_flag_at_scheduling``: §20.5 rule 2 puts the **live** flag in charge,
and the recorded one is history. And nothing computes a level, a band or a
threshold from ``raw_outcome`` — §20.6 forbids derivation, and a gate is the most
tempting place to smuggle one in.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.application.admission.commands import (
    CancelAdmissionRequestCommand,
    ConfirmAdmissionRequestCommand,
    DeclineAdmissionRequestCommand,
    DeferAdmissionRequestCommand,
    QueueForFollowUpCommand,
    RecordPlacementResultCommand,
    SchedulePlacementTestCommand,
)
from app.application.admission.handlers import (
    CancelAdmissionRequestHandler,
    ConfirmAdmissionRequestHandler,
    DeclineAdmissionRequestHandler,
    DeferAdmissionRequestHandler,
    QueueForFollowUpHandler,
    RecordPlacementResultHandler,
    SchedulePlacementTestHandler,
)
from app.db.base import Base
from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.events.admission_request_status_changed import (
    AdmissionRequestStatusChanged,
)
from app.domains.admission.identifiers import (
    AdmissionRequestId,
    PlacementTestId,
)
from app.domains.admission.value_objects import AdmissionStatus
from app.domains.admission.value_objects.applicant import Applicant
from app.domains.admission.value_objects.placement_test_status import (
    PlacementTestStatus,
)
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.admission.admission_placement_level_overrides_table import (  # noqa: E501
    admission_placement_level_overrides_table as overrides_table,
)
from app.infrastructure.persistence.admission.admission_placement_results_table import (  # noqa: E501
    admission_placement_results_table as results_table,
)
from app.infrastructure.persistence.admission.admission_placement_tests_table import (  # noqa: E501
    admission_placement_tests_table as tests_table,
)
from app.infrastructure.persistence.admission.admission_request_repository import (
    SqlAlchemyAdmissionRequestRepository,
)
from app.infrastructure.persistence.admission.admission_request_status_history_repository import (  # noqa: E501
    SqlAlchemyAdmissionRequestStatusHistoryRepository,
)
from app.infrastructure.persistence.admission.admission_request_status_history_table import (  # noqa: E501
    admission_request_status_history_table as history_table,
)
from app.infrastructure.persistence.admission.admission_requests_table import (
    admission_requests_table,
)
from app.infrastructure.persistence.admission.placement_result_repository import (
    SqlAlchemyPlacementResultRepository,
)
from app.infrastructure.persistence.admission.placement_test_repository import (
    SqlAlchemyPlacementTestRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.models.curriculum import Curriculum
from app.models.level import Level
from app.models.program import Program
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository

TENANT = "tenant-a"
OTHER = "tenant-b"


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    # Greenfield Admission tables are not on Base.metadata (§11).
    admission_requests_table.create(engine)
    history_table.create(engine)
    tests_table.create(engine)
    results_table.create(engine)
    overrides_table.create(engine)
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


@pytest.fixture
def publisher():
    return InMemoryEventPublisher()


def _capture(publisher, event_cls):
    captured = []
    publisher.subscribe(event_cls, captured.append)
    return captured


def _seed_refs(session, tenant=TENANT, *, requires_placement_test=True) -> None:
    """One program carrying the ACT-23 flag, its curriculum and one level."""
    s = Session(session.get_bind())
    try:
        s.add_all(
            [
                Program(
                    id=f"prog-{tenant}", school_id=tenant, tenant_id=tenant,
                    version=1, code="P1", name="Prog",
                    requires_placement_test=requires_placement_test,
                ),
                Curriculum(
                    id=f"cur-{tenant}", school_id=tenant, tenant_id=tenant,
                    version=1, program_id=f"prog-{tenant}", code="CUR",
                    name="Default",
                ),
                Level(
                    id=f"lvl-{tenant}-1", school_id=tenant, tenant_id=tenant,
                    version=1, curriculum_id=f"cur-{tenant}", code="L1",
                    name="Level One",
                ),
            ]
        )
        s.commit()
    finally:
        s.close()


def _set_flag(session, value: bool, tenant=TENANT) -> None:
    """Flip ``programs.requires_placement_test`` after the fact.

    §20.5 rule 2 evaluates the flag **at confirmation time**, so a test that
    wants to prove "turning it on later gates an application already in flight"
    has to be able to turn it on later."""
    s = Session(session.get_bind())
    try:
        program = s.get(Program, f"prog-{tenant}")
        program.requires_placement_test = value
        s.commit()
    finally:
        s.close()


def _seed_request(
    session, tenant=TENANT, status=AdmissionStatus.NEW, program_id=None
):
    request = AdmissionRequest.create(
        tenant_id=tenant,
        applicant=Applicant(first_name="Ada", last_name="Lovelace"),
        program_id=program_id or f"prog-{tenant}",
        level_id=f"lvl-{tenant}-1",
    )
    request.status = status
    request.pull_events()
    SqlAlchemyAdmissionRequestRepository(session, tenant_id=tenant).add(request)
    session.commit()
    return request


# --- wiring ---------------------------------------------------------------


def _repo(session, tenant=TENANT):
    return SqlAlchemyAdmissionRequestRepository(session, tenant_id=tenant)


def _history(session, tenant=TENANT):
    return SqlAlchemyAdmissionRequestStatusHistoryRepository(
        session, tenant_id=tenant
    )


def _tests_repo(session, tenant=TENANT):
    return SqlAlchemyPlacementTestRepository(session, tenant_id=tenant)


def _results_repo(session, tenant=TENANT):
    return SqlAlchemyPlacementResultRepository(session, tenant_id=tenant)


def _confirm(session, publisher, request_id, tenant=TENANT, **kw):
    """The one call under test. Seven dependencies, three of them ACT-25's:
    the Program-side reader that answers *whether* the gate fires and the two
    placement **readers** that answer *whether it is satisfied* — readers only,
    so the gate has no ``add`` path to a table it consults (field 14)."""
    return ConfirmAdmissionRequestHandler(
        _repo(session, tenant),
        SessionUnitOfWork(session),
        publisher,
        _history(session, tenant),
        ProgramRepository(session),
        _tests_repo(session, tenant),
        _results_repo(session, tenant),
    ).handle(
        ConfirmAdmissionRequestCommand(
            tenant_id=tenant, request_id=request_id, **kw
        )
    )


def _transition(session, publisher, handler_cls, command, tenant=TENANT):
    """Any other §19.4 transition — four dependencies, exactly as before ACT-25.
    The gate hangs on ``Confirm`` and on no other command."""
    return handler_cls(
        _repo(session, tenant),
        SessionUnitOfWork(session),
        publisher,
        _history(session, tenant),
    ).handle(command)


def _assert_failure(result, code):
    assert result.is_failure, result
    failure = result.error_or_none()
    assert failure.code == code, failure
    return failure


# --- placement states -----------------------------------------------------
#
# Built through the released ACT-24 commands wherever one exists, so the gate is
# read against records the application layer can actually produce. CANCELLED is
# the exception: §20.8 releases three commands and a cancellation is not among
# them, so the transition is reachable only on the aggregate (ACT-24 wrote no
# ``CancelPlacementTest`` command, handler or route on purpose).


def _schedule(session, publisher, request_id, tenant=TENANT, **kw):
    result = SchedulePlacementTestHandler(
        _repo(session, tenant),
        _tests_repo(session, tenant),
        ProgramRepository(session),
        SessionUnitOfWork(session),
        publisher,
    ).handle(
        SchedulePlacementTestCommand(
            tenant_id=tenant, request_id=request_id, **kw
        )
    )
    assert not result.is_failure, result.error_or_none()
    return result.unwrap()


def _record(session, publisher, test_id, tenant=TENANT, **kw):
    kw.setdefault("recommended_level_id", f"lvl-{tenant}-1")
    result = RecordPlacementResultHandler(
        _tests_repo(session, tenant),
        _results_repo(session, tenant),
        LevelRepository(session),
        SessionUnitOfWork(session),
        publisher,
    ).handle(
        RecordPlacementResultCommand(
            tenant_id=tenant, placement_test_id=test_id, **kw
        )
    )
    assert not result.is_failure, result.error_or_none()
    return result.unwrap()


def _cancel_test(session, test_id, tenant=TENANT) -> None:
    repo = _tests_repo(session, tenant)
    test = repo.get_by_id(PlacementTestId(test_id))
    test.cancel()
    repo.update(test)
    session.commit()


def _complete_without_result(session, test_id, tenant=TENANT) -> None:
    """SCHEDULED -> COMPLETED with no result row.

    Not reachable through ``RecordPlacementResult`` — that command writes the
    result and completes the test in one transaction — but reachable in the
    database, and §20.7 satisfies the gate on a completed test **with a result**.
    A completed-but-resultless test is therefore a state the gate must refuse
    rather than round up."""
    repo = _tests_repo(session, tenant)
    test = repo.get_by_id(PlacementTestId(test_id))
    test.complete()
    test.pull_events()
    repo.update(test)
    session.commit()


def _satisfied(session, publisher, request_id, tenant=TENANT) -> str:
    """The one state §20.7 accepts: a COMPLETED test carrying a result."""
    test = _schedule(session, publisher, request_id, tenant)
    _record(session, publisher, test.id, tenant)
    return test.id


# --- observation ----------------------------------------------------------


def _placement_rows(session):
    """Every placement row, ordered, as plain tuples — the before/after
    snapshot that shows a refusal created nothing."""
    return (
        [
            tuple(r)
            for r in session.execute(
                select(tests_table).order_by(tests_table.c.id)
            ).all()
        ],
        [
            tuple(r)
            for r in session.execute(
                select(results_table).order_by(results_table.c.id)
            ).all()
        ],
        [
            tuple(r)
            for r in session.execute(
                select(overrides_table).order_by(overrides_table.c.id)
            ).all()
        ],
    )


def _history_rows(session, request_id):
    return session.execute(
        select(history_table).where(
            history_table.c.admission_request_id == request_id
        )
    ).all()


def _stored(session, request_id, tenant=TENANT):
    return _repo(session, tenant).get_by_id(AdmissionRequestId(request_id))


class TestGateFires:
    """§20.7 — the flag decides *whether* the gate fires (§20.5 rule 1)."""

    def test_requiring_program_with_no_placement_refuses_422(
        self, session, publisher
    ):
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session)

        failure = _assert_failure(
            _confirm(session, publisher, str(request.id)), "INVALID_STATE"
        )
        # §20.7: "enough detail for the UI to name the missing placement rather
        # than say 'not allowed'". The house error map hands the caller
        # ``message`` and nothing else, so the naming has to live in it.
        assert "placement test" in failure.message
        assert "none has been recorded" in failure.message
        assert "not allowed" not in failure.message

    def test_refusal_leaves_the_request_untouched(self, session, publisher):
        """A precondition runs before the aggregate, so a refusal is not a
        half-transition: no status change, no ``version`` bump, no history row
        and no ``AdmissionRequestStatusChanged``."""
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session)
        published = _capture(publisher, AdmissionRequestStatusChanged)
        before_version = _stored(session, str(request.id)).version

        _assert_failure(
            _confirm(session, publisher, str(request.id)), "INVALID_STATE"
        )

        after = _stored(session, str(request.id))
        assert after.status is AdmissionStatus.NEW
        assert after.version == before_version
        assert _history_rows(session, str(request.id)) == []
        assert published == []

    def test_gate_blocks_rather_than_creating_a_placement_record(
        self, session, publisher
    ):
        """ACT-25 field 14 — the gate may not satisfy itself. It holds readers
        only, so this is structural; the assertion makes it observable."""
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session)
        before = _placement_rows(session)

        _assert_failure(
            _confirm(session, publisher, str(request.id)), "INVALID_STATE"
        )

        assert _placement_rows(session) == before
        assert before == ([], [], [])

    def test_flag_turned_on_after_the_application_arrived_gates_it(
        self, session, publisher
    ):
        """§20.5 rule 2 — the flag is evaluated **at confirmation time**. No
        back-dating: the request predates the requirement and is gated anyway."""
        _seed_refs(session, requires_placement_test=False)
        request = _seed_request(session)
        _set_flag(session, True)

        _assert_failure(
            _confirm(session, publisher, str(request.id)), "INVALID_STATE"
        )


class TestGateSilent:
    """Where the flag is off the gate has nothing to say (§20.5 rule 4)."""

    def test_non_requiring_program_confirms_with_no_placement(
        self, session, publisher
    ):
        _seed_refs(session, requires_placement_test=False)
        request = _seed_request(session)
        published = _capture(publisher, AdmissionRequestStatusChanged)

        result = _confirm(session, publisher, str(request.id))

        assert not result.is_failure, result.error_or_none()
        assert result.unwrap().status == AdmissionStatus.CONFIRMED
        assert _stored(session, str(request.id)).status is (
            AdmissionStatus.CONFIRMED
        )
        assert len(published) == 1

    def test_non_requiring_program_ignores_an_unsatisfied_placement(
        self, session, publisher
    ):
        """Rule 4 — "where flag and record disagree, neither overrides the
        other". A scheduled test does not *impose* a requirement the program
        does not state, so confirmation stays open."""
        _seed_refs(session, requires_placement_test=False)
        request = _seed_request(session)
        _schedule(session, publisher, str(request.id))

        result = _confirm(session, publisher, str(request.id))

        assert not result.is_failure, result.error_or_none()

    def test_flag_turned_off_releases_a_gated_request(self, session, publisher):
        """The mirror of the back-dating test: turning the requirement off
        releases the request, and §20.5 rule 3 keeps the record either way."""
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session)
        _assert_failure(
            _confirm(session, publisher, str(request.id)), "INVALID_STATE"
        )

        _set_flag(session, False)
        result = _confirm(session, publisher, str(request.id))

        assert not result.is_failure, result.error_or_none()


class TestWhatSatisfiesTheGate:
    """§20.7 — the Admission record decides *whether the requirement is met*,
    and only one shape of record meets it: a COMPLETED test with a result."""

    def test_completed_test_with_a_result_satisfies(self, session, publisher):
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session)
        _satisfied(session, publisher, str(request.id))

        result = _confirm(session, publisher, str(request.id))

        assert not result.is_failure, result.error_or_none()
        assert _stored(session, str(request.id)).status is (
            AdmissionStatus.CONFIRMED
        )

    def test_scheduled_test_does_not_satisfy(self, session, publisher):
        """"SCHEDULED does not satisfy it" — a booked test is a plan, not an
        outcome, and the message says which of the two is missing."""
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session)
        _schedule(
            session, publisher, str(request.id), scheduled_date=date(2026, 9, 1)
        )

        failure = _assert_failure(
            _confirm(session, publisher, str(request.id)), "INVALID_STATE"
        )
        assert "scheduled" in failure.message
        assert "result has not been recorded" in failure.message

    def test_cancelled_test_does_not_satisfy(self, session, publisher):
        """"CANCELLED does not satisfy it" — which is the whole reason the
        aggregate models cancellation as *not* COMPLETED (ACT-24)."""
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session)
        test = _schedule(session, publisher, str(request.id))
        _cancel_test(session, test.id)
        assert _tests_repo(session).get_by_id(
            PlacementTestId(test.id)
        ).status is PlacementTestStatus.CANCELLED

        failure = _assert_failure(
            _confirm(session, publisher, str(request.id)), "INVALID_STATE"
        )
        assert "cancelled" in failure.message

    def test_completed_test_without_a_result_does_not_satisfy(
        self, session, publisher
    ):
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session)
        test = _schedule(session, publisher, str(request.id))
        _complete_without_result(session, test.id)

        failure = _assert_failure(
            _confirm(session, publisher, str(request.id)), "INVALID_STATE"
        )
        assert "complete but no result has been recorded" in failure.message

    def test_one_satisfying_test_among_several_is_enough(
        self, session, publisher
    ):
        """A cancelled attempt followed by a completed one confirms. Nothing
        picks a "current" test — §20.10 item 1 leaves retake semantics
        undecided, so the gate asks only whether *any* record satisfies it."""
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session)
        first = _schedule(session, publisher, str(request.id))
        _cancel_test(session, first.id)
        _satisfied(session, publisher, str(request.id))

        result = _confirm(session, publisher, str(request.id))

        assert not result.is_failure, result.error_or_none()

    def test_the_recorded_flag_is_not_consulted(self, session, publisher):
        """``requires_flag_at_scheduling`` is history, not the live question.

        A test scheduled while the flag was **off** records ``False`` — and
        still satisfies a program that requires placement today, because §20.5
        rule 2 asks the program, not the record, whether the gate fires, and
        asks the record only whether a placement happened."""
        _seed_refs(session, requires_placement_test=False)
        request = _seed_request(session)
        test = _schedule(session, publisher, str(request.id))
        assert test.requires_flag_at_scheduling is False
        _record(session, publisher, test.id)
        _set_flag(session, True)

        result = _confirm(session, publisher, str(request.id))

        assert not result.is_failure, result.error_or_none()


class TestMatrixUnchanged:
    """§20.7's load-bearing claim: BR-005 is a precondition, so §19.4's matrix
    is untouched. A1 would have to be reopened if the gate added a state or an
    edge, so "unchanged" is asserted here rather than assumed."""

    @pytest.mark.parametrize(
        "status",
        [
            AdmissionStatus.NEW,
            AdmissionStatus.WAITING,
            AdmissionStatus.CONTACTED,
        ],
    )
    def test_every_legal_source_state_still_confirms(
        self, session, publisher, status
    ):
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session, status=status)
        _satisfied(session, publisher, str(request.id))

        result = _confirm(session, publisher, str(request.id))

        assert not result.is_failure, result.error_or_none()

    @pytest.mark.parametrize(
        "status",
        [
            AdmissionStatus.CONTACT_SCHEDULED,
            AdmissionStatus.DEFERRED,
            AdmissionStatus.CONFIRMED,
            AdmissionStatus.ENROLLED,
            AdmissionStatus.DECLINED,
            AdmissionStatus.CANCELLED,
        ],
    )
    def test_no_source_state_becomes_legal(self, session, publisher, status):
        """A satisfied placement opens no edge the matrix does not have."""
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session, status=status)
        _satisfied(session, publisher, str(request.id))

        _assert_failure(
            _confirm(session, publisher, str(request.id)), "CONFLICT"
        )

    @pytest.mark.parametrize(
        "status", [AdmissionStatus.DECLINED, AdmissionStatus.ENROLLED]
    )
    def test_illegal_edge_still_answers_conflict_not_the_gate(
        self, session, publisher, status
    ):
        """The gate abstains where the matrix has no CONFIRMED edge, so §19.4
        keeps the first word: a terminal request is refused as a terminal
        request, not mis-explained as a missing placement."""
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session, status=status)

        failure = _assert_failure(
            _confirm(session, publisher, str(request.id)), "CONFLICT"
        )
        assert "placement" not in failure.message.lower()

    @pytest.mark.parametrize(
        ("handler_cls", "command_cls"),
        [
            (QueueForFollowUpHandler, QueueForFollowUpCommand),
            (DeferAdmissionRequestHandler, DeferAdmissionRequestCommand),
            (DeclineAdmissionRequestHandler, DeclineAdmissionRequestCommand),
            (CancelAdmissionRequestHandler, CancelAdmissionRequestCommand),
        ],
    )
    def test_other_transitions_are_not_gated(
        self, session, publisher, handler_cls, command_cls
    ):
        """§20.7 hangs the precondition on ``Confirm`` and on no other command.
        These four take four dependencies, unchanged by ACT-25, and a missing
        placement stops none of them — declining or deferring an applicant who
        never sat a placement test is exactly what those edges are for."""
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session)

        result = _transition(
            session,
            publisher,
            handler_cls,
            command_cls(tenant_id=TENANT, request_id=str(request.id)),
        )

        assert not result.is_failure, result.error_or_none()


class TestTenantIsolation:
    """One school's placement record may not release another school's request
    (ID-008A), and a foreign program is indistinguishable from a missing one."""

    def test_another_tenants_satisfying_record_does_not_release_the_request(
        self, session, publisher
    ):
        """Written at the row level on purpose: the gate's reads are
        tenant-scoped, and the only way to prove the scope is load-bearing is to
        plant a record that would satisfy it if the scope were dropped."""
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session)
        now = datetime.now(UTC)
        session.execute(
            tests_table.insert().values(
                id="foreign-test",
                tenant_id=OTHER,
                admission_request_id=str(request.id),
                program_id=f"prog-{OTHER}",
                requires_flag_at_scheduling=True,
                status=PlacementTestStatus.COMPLETED.value,
                scheduled_date=None,
                version=1,
                created_at=now,
                updated_at=now,
            )
        )
        session.execute(
            results_table.insert().values(
                id="foreign-result",
                tenant_id=OTHER,
                placement_test_id="foreign-test",
                recommended_level_id=f"lvl-{OTHER}-1",
                version=1,
                recorded_at=now,
                created_at=now,
                updated_at=now,
            )
        )
        session.commit()

        _assert_failure(
            _confirm(session, publisher, str(request.id)), "INVALID_STATE"
        )

    def test_a_foreign_program_is_a_404(self, session, publisher):
        """404 parity (ID-008A F4) — a request anchored to another school's
        program is not an open gate and not a 422; the program simply does not
        exist as far as this tenant is concerned."""
        _seed_refs(session, TENANT, requires_placement_test=True)
        _seed_refs(session, OTHER, requires_placement_test=False)
        request = _seed_request(session, program_id=f"prog-{OTHER}")

        _assert_failure(
            _confirm(session, publisher, str(request.id)), "NOT_FOUND"
        )

    def test_a_missing_program_is_a_404(self, session, publisher):
        _seed_refs(session, requires_placement_test=True)
        request = _seed_request(session, program_id="prog-vanished")

        _assert_failure(
            _confirm(session, publisher, str(request.id)), "NOT_FOUND"
        )

    def test_a_foreign_request_is_a_404(self, session, publisher):
        """Unchanged by ACT-25 — the gate runs after the ownership probe, so it
        never becomes a way to learn another school's request exists."""
        _seed_refs(session, OTHER, requires_placement_test=True)
        request = _seed_request(session, OTHER)

        _assert_failure(
            _confirm(session, publisher, str(request.id), tenant=TENANT),
            "NOT_FOUND",
        )

