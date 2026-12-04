from __future__ import annotations

from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.student.commands import (
    CreateStudentCommand,
    LinkGuardianToStudentCommand,
    RegisterGuardianCommand,
    UnlinkGuardianFromStudentCommand,
    UpdateGuardianCommand,
    UpdateStudentCommand,
)
from app.application.student.dtos import (
    GuardianDTO,
    StudentDTO,
    StudentGuardianDTO,
)
from app.application.student.queries import (
    GetGuardianByIdQuery,
    GetStudentByIdQuery,
    ListGuardianStudentsQuery,
    ListGuardiansQuery,
    ListSiblingsQuery,
    ListStudentGuardiansQuery,
    ListStudentsQuery,
    SearchGuardiansQuery,
    SearchStudentsQuery,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.shared.result import Failure, Result
from app.domains.student.entities.guardian import Guardian
from app.domains.student.entities.student import (
    Student,
    StudentStatus,
)
from app.domains.student.entities.student_guardian import StudentGuardian
from app.domains.student.identifiers import GuardianId, StudentId
from app.domains.student.repositories import (
    GuardianRepository,
    StudentGuardianRepository,
    StudentRepository,
    StudentSearchRepository,
)


def _not_found(entity: str, entity_id: object) -> Failure:
    return Failure(code="NOT_FOUND", message=f"{entity} {entity_id} not found")


def _conflict(message: str) -> Failure:
    return Failure(code="CONFLICT", message=message)


def _validation(message: str) -> Failure:
    return Failure(code="VALIDATION", message=message)


def _guardian_dto(guardian: Guardian) -> GuardianDTO:
    """§18.5 table (1) exactly — no email, no address, no status, and no
    payer/billing/account/balance/discount field (§18.7)."""
    return GuardianDTO(
        id=str(guardian.id),
        tenant_id=guardian.tenant_id,
        full_name=guardian.full_name,
        full_name_ar=guardian.full_name_ar,
        phone=guardian.phone,
        created_at=guardian.created_at,
        updated_at=guardian.updated_at,
        version=guardian.version,
    )


def _student_guardian_dto(
    link: StudentGuardian, guardian: Guardian | None = None
) -> StudentGuardianDTO:
    """The link, with its guardian composed in at read time (never stored
    beside it — ADR-033 R-4's "snapshot prohibited" discipline)."""
    return StudentGuardianDTO(
        id=str(link.id),
        tenant_id=link.tenant_id,
        student_id=link.student_id,
        guardian_id=link.guardian_id,
        relationship=link.relationship.value,
        guardian=_guardian_dto(guardian) if guardian is not None else None,
        created_by=link.created_by,
        created_at=link.created_at,
        updated_at=link.updated_at,
        version=link.version,
    )


def _student_dto(student: Student) -> StudentDTO:
    return StudentDTO(
        id=str(student.id),
        tenant_id=student.tenant_id,
        student_code=student.student_code,
        legacy_source_code=student.legacy_source_code,
        first_name=student.first_name,
        last_name=student.last_name,
        first_name_ar=student.first_name_ar,
        last_name_ar=student.last_name_ar,
        gender=student.gender.name,
        birth_date=student.birth_date,
        email=student.email,
        phone=student.phone,
        address=student.address,
        guardian_name=student.guardian_name,
        guardian_phone=student.guardian_phone,
        enrollment_date=student.enrollment_date,
        status=student.status.name,
        created_at=student.created_at,
        updated_at=student.updated_at,
        version=student.version,
    )


class CreateStudentHandler(
    CommandHandler[CreateStudentCommand, Result[StudentDTO, Failure]]
):
    """Ratified command (ADR-037 §5) — creates the Student
    (``status=ACTIVE`` — legacy model default). Uniqueness of
    ``student_code`` per tenant -> CONFLICT 409 (R-2; dual-enforced by
    the live PG unique ``uq_students_school_id_student_code``).
    Publishes StudentCreated post-commit (ADR-037 §7). No reference
    validator — Students is the identity anchor; consumers validate
    through their own frozen readers (ADR-037 §6)."""

    def __init__(
        self,
        repository: StudentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CreateStudentCommand
    ) -> Result[StudentDTO, Failure]:
        if self._repository.find_by_student_code(
            command.tenant_id, command.student_code
        ) is not None:
            return Result.failure(
                _conflict(
                    f"Student code already exists: {command.student_code}"
                )
            )
        student = Student.create(
            tenant_id=command.tenant_id,
            student_code=command.student_code,
            legacy_source_code=command.legacy_source_code,
            first_name=command.first_name,
            last_name=command.last_name,
            first_name_ar=command.first_name_ar,
            last_name_ar=command.last_name_ar,
            gender=command.gender,
            birth_date=command.birth_date,
            email=command.email,
            phone=command.phone,
            address=command.address,
            guardian_name=command.guardian_name,
            guardian_phone=command.guardian_phone,
            enrollment_date=command.enrollment_date,
        )
        self._repository.add(student)
        self._uow.commit()
        self._event_publisher.publish_many(student.pull_events())
        return Result.success(_student_dto(student))


class UpdateStudentHandler(
    CommandHandler[UpdateStudentCommand, Result[StudentDTO, Failure]]
):
    """Ratified command (ADR-037 §5) — field edits + the status
    lifecycle edge via PUT /students/{id}:

    * ``student_code`` uniqueness probe (409 — cross-student only, R-2)
    * deactivate-guard (ADR-037 R-3): ACTIVE -> soft-terminal is
      rejected (409) while the student has live references (raw COUNT
      probe over non-terminal enrollments + any admission request + any
      assessment roster row)
    * reactivate (soft-terminal -> ACTIVE) is unrestrained (ADR-037 §5)
    * transitions between non-ACTIVE states are rejected (400 — the
      lifecycle is ACTIVE <-> INACTIVE ONLY, no status machine)
    * publishes StudentUpdated / StudentDeactivated / StudentActivated
      post-commit (ADR-037 §7).
    """

    def __init__(
        self,
        repository: StudentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: UpdateStudentCommand
    ) -> Result[StudentDTO, Failure]:
        student = self._repository.get_by_id(
            StudentId(command.student_id)
        )
        if student is None or student.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Student", command.student_id)
            )
        if (
            command.student_code is not None
            and command.student_code != student.student_code
            and self._repository.find_by_student_code(
                command.tenant_id, command.student_code
            )
            is not None
        ):
            return Result.failure(
                _conflict(
                    f"Student code already exists: {command.student_code}"
                )
            )
        # Status lifecycle edge (ADR-037 §5) — ACTIVE <-> INACTIVE ONLY.
        target_status = (
            StudentStatus.from_pg(command.status)
            if command.status is not None
            else None
        )
        if target_status is not None and target_status is not student.status:
            if student.status is StudentStatus.ACTIVE:
                # ACTIVE -> soft-terminal: the deactivate-guard.
                references = self._repository.count_references(
                    command.tenant_id, command.student_id
                )
                if references:
                    return Result.failure(
                        _conflict(
                            f"Student {command.student_id} is referenced "
                            f"by {references} live enrollment(s)/admission "
                            "request(s)/assessment roster row(s) and "
                            "cannot be deactivated"
                        )
                    )
            elif target_status is not StudentStatus.ACTIVE:
                # soft-terminal -> different soft-terminal: rejected —
                # no status machine (ADR-037 §5).
                return Result.failure(
                    _validation(
                        "Transition between inactive states is not "
                        "supported: "
                        f"{student.status.name} -> {target_status.name}"
                    )
                )

        if any(
            v is not None
            for v in (
            command.student_code,
            command.first_name,
            command.last_name,
            command.first_name_ar,
            command.last_name_ar,
            command.gender,
            command.birth_date,
                command.email,
                command.phone,
                command.address,
                command.guardian_name,
                command.guardian_phone,
            )
        ):
            student.update(
                student_code=command.student_code,
                first_name=command.first_name,
                last_name=command.last_name,
                first_name_ar=command.first_name_ar,
                last_name_ar=command.last_name_ar,
                gender=command.gender,
                birth_date=command.birth_date,
                email=command.email,
                phone=command.phone,
                address=command.address,
                guardian_name=command.guardian_name,
                guardian_phone=command.guardian_phone,
            )
        if (
            target_status is not None
            and target_status is not student.status
        ):
            if student.status is StudentStatus.ACTIVE:
                student.deactivate(target_status)
            elif target_status is StudentStatus.ACTIVE:
                student.activate()
        self._repository.update(student)
        self._uow.commit()
        self._event_publisher.publish_many(student.pull_events())
        return Result.success(_student_dto(student))


class GetStudentByIdHandler(
    QueryHandler[GetStudentByIdQuery, Result[StudentDTO, Failure]]
):
    def __init__(self, repository: StudentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetStudentByIdQuery
    ) -> Result[StudentDTO, Failure]:
        student = self._repository.get_by_id(
            StudentId(query.student_id)
        )
        if student is None or student.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("Student", query.student_id)
            )
        return Result.success(_student_dto(student))


class ListStudentsHandler(
    QueryHandler[ListStudentsQuery, Result[list[StudentDTO], Failure]]
):
    def __init__(self, repository: StudentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListStudentsQuery
    ) -> Result[list[StudentDTO], Failure]:
        students = self._repository.list_by_tenant(query.tenant_id)
        return Result.success([_student_dto(s) for s in students])


class SearchStudentsHandler(
    QueryHandler[SearchStudentsQuery, Result[list[StudentDTO], Failure]]
):
    """``students.view`` — CAP-01's ``GET /students`` read (paged, and
    filtered when ``?q`` is present).

    This handler adds **nothing** to what the repository returns: no
    matching, no scoring, no re-ordering, no de-duplication, no "did you
    mean" and — decisively — **no slicing**. The page arrives already
    bounded by SQL ``LIMIT``/``OFFSET``, so the request never materializes
    the tenant to trim it in Python. The operator reads the list and
    selects; nothing here selects for them (the guardian-search restraint,
    ADR-037 §18.10 item 1)."""

    def __init__(self, repository: StudentSearchRepository) -> None:
        self._repository = repository

    def handle(
        self, query: SearchStudentsQuery
    ) -> Result[list[StudentDTO], Failure]:
        students = self._repository.search(
            query.tenant_id, query.term, query.limit, query.offset
        )
        return Result.success([_student_dto(s) for s in students])


# ==========================================================================
# ACT-26 — guardian identity and the guardian-student link.
# ADR-037 §18 (AMENDMENT A1). Four commands, five reads, and §18.5's "and
# nothing else" applies to them: no merge, no delete, no primary-guardian
# setter, no backfill, and nothing financial (§18.7 — OD-8 in terms).
# Every handler publishes post-commit and pulls events off the aggregate,
# so a failed operation publishes nothing (§7 discipline, §18.8).
# ==========================================================================
class RegisterGuardianHandler(
    CommandHandler[RegisterGuardianCommand, Result[GuardianDTO, Failure]]
):
    """``RegisterGuardian`` (§18.8) — ``students.create`` (§18.9).

    **No duplicate probe, deliberately.** §18.5 authorizes no unique
    constraint on ``guardians`` ("two guardians may share a name and a
    phone") and §18.10 item 1 withholds every matching rule that would let
    the server decide two rows are the same person. Registering a second row
    for what may be the same person is therefore permitted and is not an
    error; reuse is the operator's decision, taken against
    ``SearchGuardians`` before this handler is reached.

    Publishes ``GuardianRegistered`` post-commit — catalog-only, zero
    subscribers (§18.8)."""

    def __init__(
        self,
        repository: GuardianRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RegisterGuardianCommand
    ) -> Result[GuardianDTO, Failure]:
        guardian = Guardian.register(
            tenant_id=command.tenant_id,
            full_name=command.full_name,
            full_name_ar=command.full_name_ar,
            phone=command.phone,
        )
        self._repository.add(guardian)
        self._uow.commit()
        self._event_publisher.publish_many(guardian.pull_events())
        return Result.success(_guardian_dto(guardian))


class UpdateGuardianHandler(
    CommandHandler[UpdateGuardianCommand, Result[GuardianDTO, Failure]]
):
    """``UpdateGuardian`` (§18.8) — ``students.update`` (§18.9).

    Same-tenant resolution first, so a cross-tenant id is a 404 exactly as
    a missing one is (the API layer answers 403 for cross-tenant on its own
    probe — ID-008A). Version-guarded UPDATE -> 409 on a lost race (P4).

    **Nothing propagates.** ``students.guardian_name`` and
    ``students.guardian_phone`` are not updated here, and no event
    subscriber updates them either: §18.6 forbids synchronising the two
    representations in either direction."""

    def __init__(
        self,
        repository: GuardianRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: UpdateGuardianCommand
    ) -> Result[GuardianDTO, Failure]:
        guardian = self._repository.get_by_id(GuardianId(command.guardian_id))
        if guardian is None or guardian.tenant_id != command.tenant_id:
            return Result.failure(_not_found("Guardian", command.guardian_id))
        guardian.update(
            full_name=command.full_name,
            full_name_ar=command.full_name_ar,
            phone=command.phone,
        )
        self._repository.update(guardian)
        self._uow.commit()
        self._event_publisher.publish_many(guardian.pull_events())
        return Result.success(_guardian_dto(guardian))


class LinkGuardianToStudentHandler(
    CommandHandler[
        LinkGuardianToStudentCommand, Result[StudentGuardianDTO, Failure]
    ]
):
    """``LinkGuardianToStudent`` (§18.8) — ``students.update`` (§18.9: link
    and unlink are "an update to the student's guardian set").

    Both sides are resolved through their own tenant-scoped repositories
    before anything is written, so a cross-tenant link cannot be created
    even by a caller who guesses a valid id from another tenant (§18.9 —
    "cross-tenant links are impossible by construction"). A missing or
    foreign id on either side is a 404.

    **Re-linking an existing pair.** ``uq_student_guardian_pair`` allows one
    row per ``(tenant_id, student_id, guardian_id)``, and §18.5 says why:
    "the relationship kind is an *attribute* of the pair, not part of its
    key — the same person is not simultaneously father and mother of one
    student". So:

    * same ``relationship`` -> **409**, the link already exists;
    * different ``relationship`` -> the in-place correction §18.5
      authorizes ("a mis-entered ``relationship`` is corrected by UPDATE"),
      version-guarded, and **eventless** — §18.8's released list of four
      events is complete and a relationship-changed event is not on it.

    Nothing here consults or writes ``students.guardian_name`` /
    ``guardian_phone`` (§18.6), and nothing financial follows from a link
    (§18.7)."""

    def __init__(
        self,
        links: StudentGuardianRepository,
        guardians: GuardianRepository,
        students: StudentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._links = links
        self._guardians = guardians
        self._students = students
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: LinkGuardianToStudentCommand
    ) -> Result[StudentGuardianDTO, Failure]:
        student = self._students.get_by_id(StudentId(command.student_id))
        if student is None or student.tenant_id != command.tenant_id:
            return Result.failure(_not_found("Student", command.student_id))
        guardian = self._guardians.get_by_id(GuardianId(command.guardian_id))
        if guardian is None or guardian.tenant_id != command.tenant_id:
            return Result.failure(_not_found("Guardian", command.guardian_id))

        existing = self._links.find_by_pair(
            command.tenant_id, command.student_id, command.guardian_id
        )
        if existing is not None:
            if existing.relationship is command.relationship:
                return Result.failure(
                    _conflict(
                        f"Guardian {command.guardian_id} is already linked "
                        f"to student {command.student_id} as "
                        f"{existing.relationship.value}"
                    )
                )
            existing.change_relationship(command.relationship)
            self._links.update(existing)
            self._uow.commit()
            self._event_publisher.publish_many(existing.pull_events())
            return Result.success(
                _student_guardian_dto(existing, guardian)
            )

        link = StudentGuardian.link(
            tenant_id=command.tenant_id,
            student_id=command.student_id,
            guardian_id=command.guardian_id,
            relationship=command.relationship,
            created_by=command.created_by,
        )
        self._links.add(link)
        self._uow.commit()
        self._event_publisher.publish_many(link.pull_events())
        return Result.success(_student_guardian_dto(link, guardian))


class UnlinkGuardianFromStudentHandler(
    CommandHandler[
        UnlinkGuardianFromStudentCommand, Result[bool, Failure]
    ]
):
    """``UnlinkGuardianFromStudent`` (§18.8) — ``students.update`` (§18.9,
    deliberately not a delete code).

    The pair identifies the link, so the handler resolves it by pair and
    answers 404 when no such association exists. Then the link row is
    **physically deleted** — §18.5's single authorized physical delete —
    and ``GuardianUnlinkedFromStudent`` publishes post-commit.

    **The guardian survives.** §18.10 item 2: "No ``DELETE`` on
    ``guardians``, no cascade from ``students``, no orphan cleanup. An
    unlinked guardian row is retained." This handler touches no
    ``guardians`` row, and no orphan check runs afterwards — a guardian with
    zero links is a valid row, not garbage."""

    def __init__(
        self,
        links: StudentGuardianRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._links = links
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: UnlinkGuardianFromStudentCommand
    ) -> Result[bool, Failure]:
        link = self._links.find_by_pair(
            command.tenant_id, command.student_id, command.guardian_id
        )
        if link is None:
            return Result.failure(
                _not_found(
                    "Guardian link",
                    f"{command.student_id}/{command.guardian_id}",
                )
            )
        link.unlink()
        self._links.remove(link)
        self._uow.commit()
        self._event_publisher.publish_many(link.pull_events())
        return Result.success(True)


class GetGuardianByIdHandler(
    QueryHandler[GetGuardianByIdQuery, Result[GuardianDTO, Failure]]
):
    """``students.view`` (§18.9). Same-tenant resolution -> 404 parity."""

    def __init__(self, repository: GuardianRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetGuardianByIdQuery
    ) -> Result[GuardianDTO, Failure]:
        guardian = self._repository.get_by_id(GuardianId(query.guardian_id))
        if guardian is None or guardian.tenant_id != query.tenant_id:
            return Result.failure(_not_found("Guardian", query.guardian_id))
        return Result.success(_guardian_dto(guardian))


class SearchGuardiansHandler(
    QueryHandler[SearchGuardiansQuery, Result[list[GuardianDTO], Failure]]
):
    """``students.view`` (§18.9) — the search-and-reuse read.

    **Several rows are a valid answer** (§18.10 item 1). This handler adds
    no matching, no scoring, no de-duplication and no "did you mean": it
    passes the term to the repository and returns what comes back, in the
    repository's order. The operator selects; nothing here selects for
    them."""

    def __init__(self, repository: GuardianRepository) -> None:
        self._repository = repository

    def handle(
        self, query: SearchGuardiansQuery
    ) -> Result[list[GuardianDTO], Failure]:
        guardians = self._repository.search(
            query.tenant_id, query.term, query.limit
        )
        return Result.success([_guardian_dto(g) for g in guardians])


class ListGuardiansHandler(
    QueryHandler[ListGuardiansQuery, Result[list[GuardianDTO], Failure]]
):
    """``students.view`` (§18.9) — GET /guardians without ``q``.

    The browse read: passes the tenant id and page bounds to
    ``GuardianRepository.list_by_tenant`` and maps whatever comes back,
    in the repository's order (newest first, ``created_at`` desc + ``id``
    asc, one SQL page). No counts, no pagination metadata, no matching and
    no de-duplication — the operator browses and opens a guardian; reuse
    stays operator-selected against the search read."""

    def __init__(self, repository: GuardianRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListGuardiansQuery
    ) -> Result[list[GuardianDTO], Failure]:
        guardians = self._repository.list_by_tenant(
            query.tenant_id, query.limit, query.offset
        )
        return Result.success([_guardian_dto(g) for g in guardians])


class ListStudentGuardiansHandler(
    QueryHandler[
        ListStudentGuardiansQuery, Result[list[StudentGuardianDTO], Failure]
    ]
):
    """``students.view`` (§18.9) — one direction of §18.2 ruling 2: the
    guardians of one student, many of them allowed.

    The guardian is composed into each link at read time. Order is the
    repository's (oldest link first) and **means nothing**: §18.10 item 4
    leaves a primary guardian and an emergency contact undecided, so this
    list has no first."""

    def __init__(
        self,
        links: StudentGuardianRepository,
        guardians: GuardianRepository,
        students: StudentRepository,
    ) -> None:
        self._links = links
        self._guardians = guardians
        self._students = students

    def handle(
        self, query: ListStudentGuardiansQuery
    ) -> Result[list[StudentGuardianDTO], Failure]:
        student = self._students.get_by_id(StudentId(query.student_id))
        if student is None or student.tenant_id != query.tenant_id:
            return Result.failure(_not_found("Student", query.student_id))
        links = self._links.list_by_student(query.tenant_id, query.student_id)
        return Result.success(
            [
                _student_guardian_dto(
                    link,
                    self._guardians.get_by_id(GuardianId(link.guardian_id)),
                )
                for link in links
            ]
        )


class ListGuardianStudentsHandler(
    QueryHandler[
        ListGuardianStudentsQuery, Result[list[StudentGuardianDTO], Failure]
    ]
):
    """``students.view`` (§18.9) — **the other direction**: the students one
    guardian stands for, many of them allowed.

    This read is why §18.6 forbids a ``parent_id`` column: "a column cannot
    express two guardians for one student **or one guardian for many
    students**". Without this handler one half of §18.2 ruling 2 would be
    unreachable, and the link table would have been built for nothing."""

    def __init__(
        self,
        links: StudentGuardianRepository,
        guardians: GuardianRepository,
    ) -> None:
        self._links = links
        self._guardians = guardians

    def handle(
        self, query: ListGuardianStudentsQuery
    ) -> Result[list[StudentGuardianDTO], Failure]:
        guardian = self._guardians.get_by_id(GuardianId(query.guardian_id))
        if guardian is None or guardian.tenant_id != query.tenant_id:
            return Result.failure(_not_found("Guardian", query.guardian_id))
        links = self._links.list_by_guardian(
            query.tenant_id, query.guardian_id
        )
        return Result.success(
            [_student_guardian_dto(link, guardian) for link in links]
        )


class ListSiblingsHandler(
    QueryHandler[ListSiblingsQuery, Result[list[StudentDTO], Failure]]
):
    """``students.view`` (§18.9) — **the sibling derivation of §18.6**.

    "A read over ``student_guardians`` — the students sharing a
    ``guardian_id`` within the tenant. No ``Sibling`` entity, no
    ``siblings`` table, no ``family_id``, no stored count, no cached sibling
    list."

    The handler asks the link repository for the ids and resolves each to
    the student it already knows how to render, so the answer is ordinary
    ``StudentDTO`` rows — **no sibling type is introduced**, which is the
    point. It is recomputed on every call: nothing is cached, nothing is
    counted into a column, and nothing groups the result under a family
    name, because no family object exists to name.

    Two students sharing *either* guardian are siblings by this read. No
    rule distinguishes half-siblings, and none may be invented — the
    primary sources describe siblings as "students sharing a guardian" and
    nothing finer.

    **Nothing financial follows.** §18.7 ships the party model with no payer
    field, no family invoice and no discount hook; §18.7 discharges §16.2
    blocker 1 only, so family billing and the sibling discount remain
    NOT_DECIDED (GD-12, E-14, OD-8, GOV-10). This list is the structural
    answer and stops there."""

    def __init__(
        self,
        links: StudentGuardianRepository,
        students: StudentRepository,
    ) -> None:
        self._links = links
        self._students = students

    def handle(
        self, query: ListSiblingsQuery
    ) -> Result[list[StudentDTO], Failure]:
        student = self._students.get_by_id(StudentId(query.student_id))
        if student is None or student.tenant_id != query.tenant_id:
            return Result.failure(_not_found("Student", query.student_id))
        sibling_ids = self._links.list_sibling_student_ids(
            query.tenant_id, query.student_id
        )
        siblings: list[StudentDTO] = []
        for sibling_id in sibling_ids:
            sibling = self._students.get_by_id(StudentId(sibling_id))
            if sibling is not None and sibling.tenant_id == query.tenant_id:
                siblings.append(_student_dto(sibling))
        return Result.success(siblings)