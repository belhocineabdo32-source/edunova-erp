"""ACT-27 — the guardian reference on the Admission record (application layer).

Authority: **ADR-037 §18.6**, with the undecided items of §18.10 held open.

Admission is the *consumer* of guardian identity and never its owner, so the
application layer has exactly one job here: resolve an operator-supplied
``guardian_id`` against the Students-owned ``guardians`` table, refuse it when
it is unknown *or* foreign, and project it back out unchanged. What this module
proves, all of it observable state:

* **fail-closed when the reader is unwired** — every pre-ACT-27 caller builds
  ``_AdmissionReferenceValidator`` positionally, with no ``guardians=``. Those
  callers keep working for requests that carry no reference, but a
  ``guardian_id`` arriving at a validator that *cannot* check it is a
  ``NOT_FOUND``, never an accepted-unverified link;
* **parity 404** — an unknown id and a foreign-tenant id fail with the same
  code *and* the same message, so a probe cannot use the error to learn that
  another school's guardian exists (ID-008A);
* **identity only** — the DTO carries an id and nothing else: no name, no
  phone, no composed guardian object (ADR-033 R-4);
* **no synchronisation in either direction** — ``guardian_name`` /
  ``guardian_phone`` are never filled from the reference and never read to
  invent one, even when they match a live guardian exactly (§18.10 item 8
  withholds the backfill, because a backfill carries a dedup rule);
* **operator-selected reuse** — two children of one guardian produce *one*
  ``guardians`` row, and two identical-looking guardians stay distinct with the
  operator's pick honoured. No handler infers a match from a phone number;
* **no handler writes a guardian** — create, confirm and cancel all leave the
  ``guardians`` rows byte-identical, versions included (§18.6).

Nothing here adds a permission code, a guardian-shaped command, or a
registration path into Admission: §18.10 item 9 leaves "may a guardian be
registered from inside the admission flow" undecided, and an undecided item is
not an invitation.
"""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.application.admission.commands import (
    CancelAdmissionRequestCommand,
    ConfirmAdmissionRequestCommand,
    CreateAdmissionRequestCommand,
)
from app.application.admission.handlers import (
    CancelAdmissionRequestHandler,
    ConfirmAdmissionRequestHandler,
    CreateAdmissionRequestHandler,
    GetAdmissionRequestByIdHandler,
    ListAdmissionRequestsHandler,
    _AdmissionReferenceValidator,
)
from app.application.admission.queries import (
    GetAdmissionRequestByIdQuery,
    ListAdmissionRequestsQuery,
)
from app.db.base import Base
from app.domains.student.entities.guardian import Guardian
from app.domains.student.identifiers import GuardianId
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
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
from app.infrastructure.persistence.admission.admission_placement_results_table import (  # noqa: E501
    admission_placement_results_table as results_table,
)
from app.infrastructure.persistence.admission.admission_placement_tests_table import (  # noqa: E501
    admission_placement_tests_table as tests_table,
)
from app.infrastructure.persistence.student.guardian_repository import (
    SqlAlchemyGuardianRepository,
)
from app.infrastructure.persistence.student.guardian_tables import (
    guardians_table,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.models.curriculum import Curriculum
from app.models.level import Level
from app.models.program import Program
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.subject_repository import SubjectRepository

TENANT = "tenant-a"
OTHER = "tenant-b"
GUARDIAN = "guardian-0001"


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    # Greenfield tables are not on ``Base.metadata`` (§11). ``guardians`` is
    # among them, and it is created here because the reference points at it —
    # not because Admission owns it.
    admission_requests_table.create(engine)
    history_table.create(engine)
    tests_table.create(engine)
    results_table.create(engine)
    guardians_table.create(engine)
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


@pytest.fixture
def publisher():
    return InMemoryEventPublisher()


def _seed_refs(session, tenant=TENANT) -> None:
    s = Session(session.get_bind())
    try:
        s.add_all(
            [
                Program(
                    id="prog-1" if tenant == TENANT else f"prog-{tenant}",
                    school_id=tenant, tenant_id=tenant, version=1,
                    code="P1", name="Prog",
                ),
                Curriculum(
                    id=f"cur-{tenant}", school_id=tenant, tenant_id=tenant,
                    version=1,
                    program_id="prog-1" if tenant == TENANT else f"prog-{tenant}",
                    code="CUR", name="Default",
                ),
                Level(
                    id="lvl-1" if tenant == TENANT else f"lvl-{tenant}",
                    school_id=tenant, tenant_id=tenant, version=1,
                    curriculum_id=f"cur-{tenant}", code="L1", name="Level One",
                ),
            ]
        )
        s.commit()
    finally:
        s.close()


def _seed_guardian(
    session,
    guardian_id=GUARDIAN,
    tenant=TENANT,
    full_name="Karim Benali",
    full_name_ar="كريم بن علي",
    phone="0555111222",
) -> str:
    """Register a guardian through the **Students** repository.

    Deliberately not through anything in Admission: §18.6 forbids any
    admission route from creating a ``guardians`` row, so a fixture that used
    one would be asserting a path that must not exist."""
    s = Session(session.get_bind())
    try:
        SqlAlchemyGuardianRepository(s, tenant_id=tenant).add(
            Guardian.register(
                tenant_id=tenant,
                full_name=full_name,
                full_name_ar=full_name_ar,
                phone=phone,
                guardian_id=GuardianId(guardian_id),
            )
        )
        s.commit()
    finally:
        s.close()
    return guardian_id


def _guardian_rows(session) -> list[tuple]:
    """Every guardian row, as comparable tuples — the ``version`` column is in
    there on purpose: an update that changed nothing observable would still
    bump it."""
    rows = session.execute(
        select(
            guardians_table.c.id,
            guardians_table.c.tenant_id,
            guardians_table.c.full_name,
            guardians_table.c.full_name_ar,
            guardians_table.c.phone,
            guardians_table.c.version,
        ).order_by(guardians_table.c.id)
    ).all()
    return [tuple(r) for r in rows]


def _repo(session, tenant=TENANT):
    return SqlAlchemyAdmissionRequestRepository(session, tenant_id=tenant)


def _history(session, tenant=TENANT):
    return SqlAlchemyAdmissionRequestStatusHistoryRepository(
        session, tenant_id=tenant
    )


def _unwired_validator(session):
    """The pre-ACT-27 construction, verbatim: five positional readers and no
    ``guardians=``. Every caller written before this act looks like this, which
    is why the keyword had to be optional — and why it has to fail closed."""
    return _AdmissionReferenceValidator(
        ProgramRepository(session),
        LevelRepository(session),
        CurriculumRepository(session),
        StudentRepository(session),
        SubjectRepository(session),
    )


def _validator(session, *, guardians=None):
    """The ACT-27 construction. ``guardians`` is left **unscoped**, exactly as
    ``api/v1/admission.py`` wires it: the tenant comparison belongs to the
    validator, so passing a pre-scoped reader would let the repository's own
    filter answer the isolation tests instead of the code under test."""
    return _AdmissionReferenceValidator(
        ProgramRepository(session),
        LevelRepository(session),
        CurriculumRepository(session),
        StudentRepository(session),
        SubjectRepository(session),
        guardians=(
            SqlAlchemyGuardianRepository(session)
            if guardians is None
            else guardians
        ),
    )


def _create_cmd(**kw):
    defaults = {
        "tenant_id": TENANT,
        "first_name": "Ada",
        "last_name": "Lovelace",
        "program_id": "prog-1",
        "level_id": "lvl-1",
    }
    defaults.update(kw)
    return CreateAdmissionRequestCommand(**defaults)


def _create(session, publisher, command, *, validator=None, tenant=TENANT):
    """Run ``CreateAdmissionRequest`` and hand back the raw ``Result`` so both
    the accepted link and the refused one can be asserted."""
    return CreateAdmissionRequestHandler(
        _repo(session, tenant),
        SessionUnitOfWork(session),
        publisher,
        _validator(session) if validator is None else validator,
    ).handle(command)


def _created(session, publisher, command, **kw):
    result = _create(session, publisher, command, **kw)
    assert not result.is_failure, result.error_or_none()
    return result.unwrap()


def _assert_failure(result, code):
    assert result.is_failure
    failure = result.error_or_none()
    assert failure.code == code, failure
    return failure


def _confirm(session, publisher, request_id, tenant=TENANT):
    return ConfirmAdmissionRequestHandler(
        _repo(session, tenant),
        SessionUnitOfWork(session),
        publisher,
        _history(session, tenant),
        ProgramRepository(session),
        SqlAlchemyPlacementTestRepository(session, tenant_id=tenant),
        SqlAlchemyPlacementResultRepository(session, tenant_id=tenant),
    ).handle(
        ConfirmAdmissionRequestCommand(tenant_id=tenant, request_id=request_id)
    )


def _cancel(session, publisher, request_id, tenant=TENANT):
    return CancelAdmissionRequestHandler(
        _repo(session, tenant),
        SessionUnitOfWork(session),
        publisher,
        _history(session, tenant),
    ).handle(
        CancelAdmissionRequestCommand(tenant_id=tenant, request_id=request_id)
    )


class TestFailClosedWhenTheReaderIsUnwired:
    """§18.6 — a reference that cannot be checked is not a reference."""

    def test_guardian_id_without_a_reader_is_not_found(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        _seed_guardian(session)  # the guardian genuinely exists
        result = _create(
            session, publisher, _create_cmd(guardian_id=GUARDIAN),
            validator=_unwired_validator(session),
        )
        # Refused *despite* the row existing: the validator has no way to see
        # it, and "cannot verify" resolves to NOT_FOUND, never to "accept".
        _assert_failure(result, "NOT_FOUND")

    def test_refusal_writes_no_admission_row(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_guardian(session)
        _create(
            session, publisher, _create_cmd(guardian_id=GUARDIAN),
            validator=_unwired_validator(session),
        )
        listed = ListAdmissionRequestsHandler(_repo(session)).handle(
            ListAdmissionRequestsQuery(tenant_id=TENANT)
        )
        assert listed.unwrap() == []

    def test_pre_act27_callers_still_work_without_a_reference(
        self, session, publisher
    ) -> None:
        """The keyword is optional so that every handler built before this act
        keeps compiling *and* keeps passing. A request that carries no
        ``guardian_id`` never touches the reader, wired or not."""
        _seed_refs(session)
        dto = _created(
            session, publisher, _create_cmd(),
            validator=_unwired_validator(session),
        )
        assert dto.guardian_id is None


class TestWiredResolution:
    """The accepted link — identity and nothing more (R-4)."""

    def test_existing_guardian_is_accepted_and_echoed(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        _seed_guardian(session)
        dto = _created(session, publisher, _create_cmd(guardian_id=GUARDIAN))
        assert dto.guardian_id == GUARDIAN

    def test_reference_is_optional(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_guardian(session)
        dto = _created(session, publisher, _create_cmd())
        assert dto.guardian_id is None

    def test_dto_carries_the_id_and_no_guardian_data(
        self, session, publisher
    ) -> None:
        """A DTO that composed the guardian in would put guardian data back
        inside Admission, which is precisely what R-4 forbids.

        ACT-01 (OWNER DECISION 2) adds ``guardian_relationship`` to the
        allowed set and nothing else: the relationship is an attribute of the
        (student, guardian) pair (§18.5), captured at intake, not a copy of a
        field the ``guardians`` row owns. A ``guardian_full_name`` or a
        ``guardian_created_at`` on this DTO would still fail here."""
        _seed_refs(session)
        _seed_guardian(session)
        dto = _created(session, publisher, _create_cmd(guardian_id=GUARDIAN))
        assert dto.guardian_id == GUARDIAN
        assert dto.guardian_name is None
        assert dto.guardian_phone is None
        assert dto.guardian_relationship is None
        fields = set(vars(dto))
        assert "guardian" not in fields
        assert not any(
            f.startswith("guardian_") and f
            not in {
                "guardian_id",
                "guardian_name",
                "guardian_phone",
                "guardian_relationship",
            }
            for f in fields
        ), sorted(fields)

    def test_reference_is_a_plain_string_not_a_value_object(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        _seed_guardian(session)
        dto = _created(session, publisher, _create_cmd(guardian_id=GUARDIAN))
        assert type(dto.guardian_id) is str


class TestParity404:
    """ID-008A — unknown and foreign must be indistinguishable."""

    def test_unknown_guardian_is_not_found(self, session, publisher) -> None:
        _seed_refs(session)
        result = _create(
            session, publisher, _create_cmd(guardian_id="ghost-1")
        )
        _assert_failure(result, "NOT_FOUND")

    def test_foreign_tenant_guardian_is_not_found(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        _seed_guardian(session, guardian_id="grd-b", tenant=OTHER)
        result = _create(
            session, publisher, _create_cmd(guardian_id="grd-b")
        )
        _assert_failure(result, "NOT_FOUND")

    def test_unknown_and_foreign_are_word_for_word_identical(
        self, session, publisher
    ) -> None:
        """Same code *and* same message. A differing message would leak the
        existence of another school's guardian to anyone able to guess an id."""
        _seed_refs(session)
        _seed_guardian(session, guardian_id="same-id", tenant=OTHER)
        foreign = _assert_failure(
            _create(session, publisher, _create_cmd(guardian_id="same-id")),
            "NOT_FOUND",
        )
        # A fresh session/tenant pair, so the second probe cannot see the row
        # at all — the only difference is that here it truly does not exist.
        unknown = _assert_failure(
            _create(session, publisher, _create_cmd(guardian_id="same-id-x")),
            "NOT_FOUND",
        )
        assert foreign.message.replace("same-id", "X") == (
            unknown.message.replace("same-id-x", "X")
        )

    def test_a_refused_reference_writes_nothing(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        _seed_guardian(session, guardian_id="grd-b", tenant=OTHER)
        before = _guardian_rows(session)
        _create(session, publisher, _create_cmd(guardian_id="grd-b"))
        assert _guardian_rows(session) == before
        listed = ListAdmissionRequestsHandler(_repo(session)).handle(
            ListAdmissionRequestsQuery(tenant_id=TENANT)
        )
        assert listed.unwrap() == []


class TestProjectionThroughQueries:
    """``_request_dto`` is the single projection — every read goes through it."""

    def test_get_by_id_keeps_the_reference(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_guardian(session)
        dto = _created(session, publisher, _create_cmd(guardian_id=GUARDIAN))
        fetched = GetAdmissionRequestByIdHandler(_repo(session)).handle(
            GetAdmissionRequestByIdQuery(tenant_id=TENANT, request_id=dto.id)
        )
        assert fetched.unwrap().guardian_id == GUARDIAN

    def test_list_keeps_the_reference(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_guardian(session)
        _created(session, publisher, _create_cmd(guardian_id=GUARDIAN))
        listed = ListAdmissionRequestsHandler(_repo(session)).handle(
            ListAdmissionRequestsQuery(tenant_id=TENANT)
        )
        assert [d.guardian_id for d in listed.unwrap()] == [GUARDIAN]

    def test_list_mixes_referenced_and_unreferenced_rows(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        _seed_guardian(session)
        _created(session, publisher, _create_cmd(guardian_id=GUARDIAN))
        _created(session, publisher, _create_cmd(first_name="Bob"))
        listed = ListAdmissionRequestsHandler(_repo(session)).handle(
            ListAdmissionRequestsQuery(tenant_id=TENANT)
        )
        assert sorted(
            (d.guardian_id or "") for d in listed.unwrap()
        ) == ["", GUARDIAN]

    def test_reference_survives_a_transition(self, session, publisher) -> None:
        """The reference is not part of the status machine, so no §19.4 edge may
        clear it — including the version bump that comes with one."""
        _seed_refs(session)
        _seed_guardian(session)
        dto = _created(session, publisher, _create_cmd(guardian_id=GUARDIAN))
        confirmed = _confirm(session, publisher, dto.id)
        assert not confirmed.is_failure, confirmed.error_or_none()
        after = confirmed.unwrap()
        assert after.guardian_id == GUARDIAN
        assert after.version > dto.version

    def test_reference_survives_cancellation(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_guardian(session)
        dto = _created(session, publisher, _create_cmd(guardian_id=GUARDIAN))
        cancelled = _cancel(session, publisher, dto.id)
        assert not cancelled.is_failure, cancelled.error_or_none()
        assert cancelled.unwrap().guardian_id == GUARDIAN


class TestNoSynchronisationInEitherDirection:
    """§18.6 / §18.10 item 8 — the free-text columns and the reference are two
    independent facts. No handler copies one into the other."""

    def test_reference_does_not_fill_the_free_text(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        _seed_guardian(session)
        dto = _created(session, publisher, _create_cmd(guardian_id=GUARDIAN))
        assert dto.guardian_name is None
        assert dto.guardian_phone is None

    def test_free_text_does_not_invent_a_reference(
        self, session, publisher
    ) -> None:
        """Even with a guardian row whose name *and* phone match character for
        character: the match is not a link, because deciding that it is would be
        a dedup rule and §18.10 item 1 withholds every one of them."""
        _seed_refs(session)
        _seed_guardian(session)
        dto = _created(
            session, publisher,
            _create_cmd(
                guardian_name="Karim Benali", guardian_phone="0555111222"
            ),
        )
        assert dto.guardian_id is None
        assert dto.guardian_name == "Karim Benali"

    def test_both_representations_coexist_while_disagreeing(
        self, session, publisher
    ) -> None:
        """The operator typed one name and picked a different guardian. Nothing
        reconciles them, nothing warns, nothing overwrites — Admission stores
        what it was given."""
        _seed_refs(session)
        _seed_guardian(session)
        dto = _created(
            session, publisher,
            _create_cmd(
                guardian_name="Someone Else",
                guardian_phone="0666000000",
                guardian_id=GUARDIAN,
            ),
        )
        assert dto.guardian_id == GUARDIAN
        assert dto.guardian_name == "Someone Else"
        assert dto.guardian_phone == "0666000000"
        # And the guardian row is untouched by the disagreement.
        assert _guardian_rows(session) == [
            (GUARDIAN, TENANT, "Karim Benali", "كريم بن علي", "0555111222", 1)
        ]


class TestOperatorSelectedReuse:
    """§18.10 item 1 — reuse is a choice the operator makes, not a match the
    system computes. ACT-27 field 11 asks for the row count, so that is what is
    asserted: a rule that created a second row would show up here."""

    def test_second_child_reuses_the_same_guardian_row(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        _seed_guardian(session)
        first = _created(
            session, publisher,
            _create_cmd(first_name="Ada", guardian_id=GUARDIAN),
        )
        second = _created(
            session, publisher,
            _create_cmd(first_name="Yacine", guardian_id=GUARDIAN),
        )
        assert first.id != second.id
        assert first.guardian_id == second.guardian_id == GUARDIAN
        # One guardian, two children — no second row was created for the second
        # child, and none was updated for it either (version still 1).
        assert len(_guardian_rows(session)) == 1
        assert _guardian_rows(session)[0][-1] == 1

    def test_two_identical_looking_guardians_stay_distinct(
        self, session, publisher
    ) -> None:
        """Same name, same phone, two rows. Students allows it — ``guardians``
        carries no unique constraint — so Admission must honour the id it was
        handed rather than collapsing the pair."""
        _seed_refs(session)
        _seed_guardian(session, guardian_id="grd-1")
        _seed_guardian(session, guardian_id="grd-2")
        one = _created(session, publisher, _create_cmd(guardian_id="grd-1"))
        two = _created(
            session, publisher,
            _create_cmd(first_name="Yacine", guardian_id="grd-2"),
        )
        assert (one.guardian_id, two.guardian_id) == ("grd-1", "grd-2")
        assert len(_guardian_rows(session)) == 2

    def test_the_operators_pick_is_honoured_verbatim(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        _seed_guardian(session, guardian_id="grd-1", phone="0555111222")
        _seed_guardian(session, guardian_id="grd-2", phone="0555111222")
        # Same phone on both rows: an inference rule would have picked one of
        # them for us. The reference stays exactly what was submitted.
        dto = _created(session, publisher, _create_cmd(guardian_id="grd-2"))
        assert dto.guardian_id == "grd-2"


class TestNoHandlerWritesAGuardian:
    """§18.6 — Admission reads and links. It never owns.

    ADR-033 R-4 is contradicted the moment an admission handler upserts a
    guardian, so the whole write surface is checked against a byte-comparison of
    the table, ``version`` included."""

    def test_linking_leaves_the_guardian_table_byte_identical(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        _seed_guardian(session)
        before = _guardian_rows(session)
        _created(session, publisher, _create_cmd(guardian_id=GUARDIAN))
        assert _guardian_rows(session) == before

    def test_free_text_creates_no_guardian_row(
        self, session, publisher
    ) -> None:
        """The tempting shortcut: "the operator typed a name, register it".
        §18.10 item 9 leaves that undecided, so it must not exist yet."""
        _seed_refs(session)
        _created(
            session, publisher,
            _create_cmd(
                guardian_name="Nadia Haddad", guardian_phone="0555999888"
            ),
        )
        assert _guardian_rows(session) == []

    def test_the_whole_write_surface_leaves_guardians_untouched(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        _seed_guardian(session)
        before = _guardian_rows(session)
        confirmed = _created(
            session, publisher, _create_cmd(guardian_id=GUARDIAN)
        )
        assert not _confirm(session, publisher, confirmed.id).is_failure
        cancelled = _created(
            session, publisher,
            _create_cmd(first_name="Yacine", guardian_id=GUARDIAN),
        )
        assert not _cancel(session, publisher, cancelled.id).is_failure
        # Create, confirm and cancel between them, and not one guardian byte
        # moved — no upsert, no touch, no cascade delete.
        assert _guardian_rows(session) == before

    def test_the_admission_handlers_module_only_ever_reads_a_guardian(
        self,
    ) -> None:
        """A structural guard beside the behavioural ones. The behavioural tests
        prove no *current* path writes a guardian; this one makes the next write
        fail at review, by pinning the guardian reader to reads only."""
        import inspect
        import re

        from app.application.admission import handlers

        source = inspect.getsource(handlers)
        calls = set(re.findall(r"self\._guardians\.(\w+)", source))
        assert calls == {"get_by_id"}, sorted(calls)
        assert "Guardian.register" not in source
        assert "guardians_table" not in source


class TestHistoricalRowsRemainReadable:
    """ACT-27 field 11 — the free-text columns are never deprecated. A row
    written before this act must keep reading, reference or no reference."""

    def test_a_legacy_free_text_row_reads_with_a_null_reference(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        legacy = _created(
            session, publisher,
            _create_cmd(
                guardian_name="Old Record", guardian_phone="0555000111"
            ),
        )
        fetched = GetAdmissionRequestByIdHandler(_repo(session)).handle(
            GetAdmissionRequestByIdQuery(tenant_id=TENANT, request_id=legacy.id)
        )
        dto = fetched.unwrap()
        assert dto.guardian_id is None
        assert (dto.guardian_name, dto.guardian_phone) == (
            "Old Record", "0555000111"
        )

    def test_legacy_rows_survive_a_transition_untouched(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        legacy = _created(
            session, publisher, _create_cmd(guardian_name="Old Record")
        )
        confirmed = _confirm(session, publisher, legacy.id)
        dto = confirmed.unwrap()
        assert dto.guardian_name == "Old Record"
        assert dto.guardian_id is None


class TestTenantIsolation:
    """ADR-028 P3 — the reference is resolved in the requesting tenant only."""

    def test_each_tenant_links_its_own_guardian(
        self, session, publisher
    ) -> None:
        _seed_refs(session)
        _seed_refs(session, tenant=OTHER)
        _seed_guardian(session, guardian_id="grd-a", tenant=TENANT)
        _seed_guardian(session, guardian_id="grd-b", tenant=OTHER)
        mine = _created(session, publisher, _create_cmd(guardian_id="grd-a"))
        theirs = _created(
            session, publisher,
            _create_cmd(
                tenant_id=OTHER,
                program_id=f"prog-{OTHER}",
                level_id=f"lvl-{OTHER}",
                guardian_id="grd-b",
            ),
            validator=_validator(session),
            tenant=OTHER,
        )
        assert mine.guardian_id == "grd-a"
        assert theirs.guardian_id == "grd-b"

    def test_neither_tenant_can_reach_across(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_refs(session, tenant=OTHER)
        _seed_guardian(session, guardian_id="grd-a", tenant=TENANT)
        _seed_guardian(session, guardian_id="grd-b", tenant=OTHER)
        _assert_failure(
            _create(session, publisher, _create_cmd(guardian_id="grd-b")),
            "NOT_FOUND",
        )
        _assert_failure(
            _create(
                session, publisher,
                _create_cmd(
                    tenant_id=OTHER,
                    program_id=f"prog-{OTHER}",
                    level_id=f"lvl-{OTHER}",
                    guardian_id="grd-a",
                ),
                tenant=OTHER,
            ),
            "NOT_FOUND",
        )

    def test_a_tenant_scoped_reader_refuses_the_same_way(
        self, session, publisher
    ) -> None:
        """Production wires the reader unscoped and lets the validator compare
        tenants. Scoping the reader instead must not change the answer — the two
        defences agree, so neither one is load-bearing on its own."""
        _seed_refs(session)
        _seed_guardian(session, guardian_id="grd-b", tenant=OTHER)
        _assert_failure(
            _create(
                session, publisher, _create_cmd(guardian_id="grd-b"),
                validator=_validator(
                    session,
                    guardians=SqlAlchemyGuardianRepository(
                        session, tenant_id=TENANT
                    ),
                ),
            ),
            "NOT_FOUND",
        )
