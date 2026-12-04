"""ACT-26 (ADR-037 §18, Amendment A1) — guardian application-layer tests.

Covers the nine handlers §18.8/§18.9 release — four commands and five
reads — and the rulings that shape them:

* ``RegisterGuardian`` performs **no duplicate probe**: two guardians may
  share a name and a phone (§18.5), and §18.10 item 1 withholds every
  matching rule that would let the server decide two rows are one person;
* ``UpdateGuardian`` answers 404 for a cross-tenant id exactly as for a
  missing one, and **propagates nothing** to
  ``students.guardian_name``/``guardian_phone`` (§18.6 — no synchronisation
  in either direction, "neither a trigger, nor a mapper side effect, nor a
  backfill");
* ``LinkGuardianToStudent`` resolves **both** sides through their own
  tenant-scoped repositories first (§18.9 — a cross-tenant link is
  impossible by construction), 409s on an already-linked pair with the same
  relationship, and performs the **eventless in-place correction** §18.5
  authorizes when the relationship differs;
* ``UnlinkGuardianFromStudent`` 404s on a pair that is not linked, deletes
  the link row, and **retains the guardian** (§18.10 item 2);
* ``SearchGuardians`` may legitimately return several rows and ranks
  nothing (§18.10 item 1);
* both list directions answer (§18.2 ruling 2 — the second is the one a
  ``parent_id`` column could not have expressed); and
* ``ListSiblings`` derives siblings on every call and answers with ordinary
  ``StudentDTO`` rows — no ``Sibling`` type, no cache, no count, and nothing
  financial (§18.7 — OD-8 in terms).
"""

from __future__ import annotations

from app.application.event_publisher import EventPublisher
from app.application.student.commands import (
    LinkGuardianToStudentCommand,
    RegisterGuardianCommand,
    UnlinkGuardianFromStudentCommand,
    UpdateGuardianCommand,
)
from app.application.student.dtos import StudentDTO
from app.application.student.handlers import (
    GetGuardianByIdHandler,
    LinkGuardianToStudentHandler,
    ListGuardianStudentsHandler,
    ListSiblingsHandler,
    ListStudentGuardiansHandler,
    RegisterGuardianHandler,
    SearchGuardiansHandler,
    UnlinkGuardianFromStudentHandler,
    UpdateGuardianHandler,
)
from app.application.student.queries import (
    GetGuardianByIdQuery,
    ListGuardianStudentsQuery,
    ListSiblingsQuery,
    ListStudentGuardiansQuery,
    SearchGuardiansQuery,
)
from app.domains.student.entities.guardian import Guardian
from app.domains.student.entities.student import Gender, Student
from app.domains.student.entities.student_guardian import StudentGuardian
from app.domains.student.events.guardian_linked_to_student import (
    GuardianLinkedToStudent,
)
from app.domains.student.events.guardian_registered import GuardianRegistered
from app.domains.student.events.guardian_unlinked_from_student import (
    GuardianUnlinkedFromStudent,
)
from app.domains.student.events.guardian_updated import GuardianUpdated
from app.domains.student.identifiers import GuardianId, StudentId
from app.domains.student.repositories import StudentRepository
from app.domains.student.repositories.guardian_repository import (
    GuardianRepository,
)
from app.domains.student.repositories.student_guardian_repository import (
    StudentGuardianRepository,
)
from app.domains.student.value_objects.guardian_relationship import (
    GuardianRelationship,
)

TENANT_A = "school-a"
TENANT_B = "school-b"


class _FakeStudentRepo(StudentRepository):
    def __init__(self, rows=None, scope: str | None = None) -> None:
        self._rows: dict[str, Student] = rows if rows is not None else {}
        self._scope = scope

    def scoped(self, tenant_id: str) -> "_FakeStudentRepo":
        return _FakeStudentRepo(self._rows, tenant_id)

    def get_by_id(self, id: StudentId):
        row = self._rows.get(str(id))
        if row is not None and row.tenant_id != self._scope:
            return None
        return row

    def exists_by_id(self, id: StudentId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str):
        return [s for s in self._rows.values() if s.tenant_id == tenant_id]

    def find_by_student_code(self, tenant_id: str, student_code: str):
        for s in self._rows.values():
            if s.tenant_id == tenant_id and s.student_code == student_code:
                return s
        return None

    def count_references(self, tenant_id: str, student_id: str) -> int:
        return 0

    def add(self, student: Student) -> None:
        if self._scope is None:
            raise ValueError("add() requires a tenant_id")
        self._rows[str(student.id)] = student

    def update(self, student: Student) -> None:
        if self._scope is None:
            raise ValueError("update() requires a tenant_id")
        self._rows[str(student.id)] = student


class _FakeGuardianRepo(GuardianRepository):
    """In-memory ``GuardianRepository`` — mirrors the certified SqlAlchemy
    semantics: tenant-scoped reads, unscoped writes refused, **no
    uniqueness of any kind**, and a plain contains-match search with no
    normalisation and no ranking. There is no ``remove`` here for the same
    reason there is none on the real repository (§18.10 item 2)."""

    def __init__(self, rows=None, scope: str | None = None) -> None:
        self._rows: dict[str, Guardian] = rows if rows is not None else {}
        self._scope = scope

    def scoped(self, tenant_id: str) -> "_FakeGuardianRepo":
        return _FakeGuardianRepo(self._rows, tenant_id)

    def get_by_id(self, id: GuardianId):
        row = self._rows.get(str(id))
        if row is not None and row.tenant_id != self._scope:
            return None
        return row

    def exists_by_id(self, id: GuardianId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str, limit: int = 20, offset: int = 0):
        rows = [g for g in self._rows.values() if g.tenant_id == tenant_id]
        return rows[offset : offset + limit]

    def search(self, tenant_id: str, term: str, limit: int = 50):
        needle = (term or "").strip().lower()
        if not needle:
            return []
        hits = [
            g
            for g in self._rows.values()
            if g.tenant_id == tenant_id
            and any(
                needle in (field or "").lower()
                for field in (g.full_name, g.full_name_ar, g.phone)
            )
        ]
        return sorted(hits, key=lambda g: (g.full_name, str(g.id)))[:limit]

    def add(self, guardian: Guardian) -> None:
        if self._scope is None:
            raise ValueError("add() requires a tenant_id")
        self._rows[str(guardian.id)] = guardian

    def update(self, guardian: Guardian) -> None:
        if self._scope is None:
            raise ValueError("update() requires a tenant_id")
        self._rows[str(guardian.id)] = guardian


class _FakeLinkRepo(StudentGuardianRepository):
    """In-memory ``StudentGuardianRepository``. ``remove`` is a real
    deletion of the link row and touches no guardian, exactly as §18.5
    rules; ``list_sibling_student_ids`` is the §18.6 self-join expressed in
    Python."""

    def __init__(self, rows=None, scope: str | None = None) -> None:
        self._rows: dict[str, StudentGuardian] = (
            rows if rows is not None else {}
        )
        self._scope = scope

    def scoped(self, tenant_id: str) -> "_FakeLinkRepo":
        return _FakeLinkRepo(self._rows, tenant_id)

    def get_by_id(self, id):
        row = self._rows.get(str(id))
        if row is not None and row.tenant_id != self._scope:
            return None
        return row

    def exists_by_id(self, id) -> bool:
        return self.get_by_id(id) is not None

    def list_by_student(self, tenant_id: str, student_id: str):
        return [
            link
            for link in self._rows.values()
            if link.tenant_id == tenant_id and link.student_id == student_id
        ]

    def list_by_guardian(self, tenant_id: str, guardian_id: str):
        return [
            link
            for link in self._rows.values()
            if link.tenant_id == tenant_id and link.guardian_id == guardian_id
        ]

    def find_by_pair(self, tenant_id: str, student_id: str, guardian_id: str):
        for link in self._rows.values():
            if (
                link.tenant_id == tenant_id
                and link.student_id == student_id
                and link.guardian_id == guardian_id
            ):
                return link
        return None

    def list_sibling_student_ids(
        self, tenant_id: str, student_id: str
    ) -> list[str]:
        mine = {
            link.guardian_id
            for link in self.list_by_student(tenant_id, student_id)
        }
        return sorted(
            {
                link.student_id
                for link in self._rows.values()
                if link.tenant_id == tenant_id
                and link.guardian_id in mine
                and link.student_id != student_id
            }
        )

    def add(self, link: StudentGuardian) -> None:
        if self._scope is None:
            raise ValueError("add() requires a tenant_id")
        self._rows[str(link.id)] = link

    def update(self, link: StudentGuardian) -> None:
        if self._scope is None:
            raise ValueError("update() requires a tenant_id")
        self._rows[str(link.id)] = link

    def remove(self, link: StudentGuardian) -> None:
        if self._scope is None:
            raise ValueError("remove() requires a tenant_id")
        self._rows.pop(str(link.id), None)


class _FakeUoW:
    def __init__(self) -> None:
        self.commits = 0

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:  # pragma: no cover
        pass


class _FakePublisher(EventPublisher):
    def __init__(self) -> None:
        self.published: list = []

    def publish(self, event) -> None:
        self.published.append(event)

    def publish_many(self, events) -> None:
        self.published.extend(events)

    def subscribe(self, event_type, handler) -> None:
        pass


class _Ctx:
    """The three repositories, a UoW and a publisher, all scoped to one
    tenant — the wiring every handler below receives."""

    def __init__(self, tenant: str = TENANT_A) -> None:
        self.students = _FakeStudentRepo().scoped(tenant)
        self.guardians = _FakeGuardianRepo().scoped(tenant)
        self.links = _FakeLinkRepo().scoped(tenant)
        self.uow = _FakeUoW()
        self.publisher = _FakePublisher()

    # ---- seeding ---------------------------------------------------------

    def student(
        self, *, tenant_id: str = TENANT_A, student_code: str = "STU-0001"
    ) -> Student:
        student = Student.create(
            tenant_id=tenant_id,
            student_code=student_code,
            first_name="Ada",
            last_name="Lovelace",
            gender=Gender.FEMALE,
            guardian_name="Mary (free text)",
            guardian_phone="0555-legacy",
        )
        self.students.scoped(tenant_id).add(student)
        student.pull_events()
        return student

    def guardian(
        self,
        *,
        tenant_id: str = TENANT_A,
        full_name: str = "George Byron",
        full_name_ar: str | None = None,
        phone: str | None = "0555000111",
    ) -> Guardian:
        guardian = Guardian.register(
            tenant_id=tenant_id,
            full_name=full_name,
            full_name_ar=full_name_ar,
            phone=phone,
        )
        self.guardians.scoped(tenant_id).add(guardian)
        guardian.pull_events()
        return guardian

    def link(
        self,
        student: Student,
        guardian: Guardian,
        *,
        tenant_id: str = TENANT_A,
        relationship: GuardianRelationship = GuardianRelationship.FATHER,
    ) -> StudentGuardian:
        link = StudentGuardian.link(
            tenant_id=tenant_id,
            student_id=str(student.id),
            guardian_id=str(guardian.id),
            relationship=relationship,
            created_by="user-1",
        )
        self.links.scoped(tenant_id).add(link)
        link.pull_events()
        return link

    # ---- handlers --------------------------------------------------------

    @property
    def register(self) -> RegisterGuardianHandler:
        return RegisterGuardianHandler(
            self.guardians, self.uow, self.publisher
        )

    @property
    def update(self) -> UpdateGuardianHandler:
        return UpdateGuardianHandler(self.guardians, self.uow, self.publisher)

    @property
    def link_handler(self) -> LinkGuardianToStudentHandler:
        return LinkGuardianToStudentHandler(
            self.links,
            self.guardians,
            self.students,
            self.uow,
            self.publisher,
        )

    @property
    def unlink(self) -> UnlinkGuardianFromStudentHandler:
        return UnlinkGuardianFromStudentHandler(
            self.links, self.uow, self.publisher
        )


class TestRegisterGuardian:
    def test_happy_path_publishes_guardian_registered(self) -> None:
        ctx = _Ctx()
        result = ctx.register.handle(
            RegisterGuardianCommand(
                tenant_id=TENANT_A,
                full_name="George Byron",
                full_name_ar="جورج",
                phone="0555000111",
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.tenant_id == TENANT_A
        assert dto.full_name == "George Byron"
        assert dto.full_name_ar == "جورج"
        assert dto.phone == "0555000111"
        assert ctx.uow.commits == 1
        assert [type(e) for e in ctx.publisher.published] == [
            GuardianRegistered
        ]
        assert ctx.publisher.published[0].tenant_id == TENANT_A

    def test_optional_fields_are_not_derived(self) -> None:
        """P-07 — a missing Arabic name is an explicit NULL, never generated
        from ``full_name`` (§18.5)."""
        ctx = _Ctx()
        dto = ctx.register.handle(
            RegisterGuardianCommand(tenant_id=TENANT_A, full_name="Solo")
        ).unwrap()
        assert dto.full_name_ar is None
        assert dto.phone is None

    def test_a_second_guardian_with_the_same_name_and_phone_is_accepted(
        self,
    ) -> None:
        """§18.5 — "two guardians may share a name and a phone"; §18.10 item
        1 withholds every rule that would make a duplicate probe meaningful.
        Registering what may be the same person again is **not** an error."""
        ctx = _Ctx()
        command = RegisterGuardianCommand(
            tenant_id=TENANT_A, full_name="George Byron", phone="0555000111"
        )
        first = ctx.register.handle(command)
        second = ctx.register.handle(command)
        assert first.is_success
        assert second.is_success
        assert first.unwrap().id != second.unwrap().id
        assert len(ctx.guardians.list_by_tenant(TENANT_A)) == 2

    def test_registration_writes_nothing_to_the_student_free_text(
        self,
    ) -> None:
        """§18.6 — the two representations are never synchronised. A guardian
        registered here leaves ``students.guardian_name`` exactly as it
        was."""
        ctx = _Ctx()
        student = ctx.student()
        ctx.register.handle(
            RegisterGuardianCommand(tenant_id=TENANT_A, full_name="George")
        )
        assert student.guardian_name == "Mary (free text)"
        assert student.guardian_phone == "0555-legacy"


class TestUpdateGuardian:
    def test_partial_update_publishes_guardian_updated(self) -> None:
        ctx = _Ctx()
        guardian = ctx.guardian(full_name="George Byron", phone="0555000111")
        result = ctx.update.handle(
            UpdateGuardianCommand(
                tenant_id=TENANT_A,
                guardian_id=str(guardian.id),
                full_name="George Gordon Byron",
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.full_name == "George Gordon Byron"
        # Omitted fields are untouched.
        assert dto.phone == "0555000111"
        assert ctx.uow.commits == 1
        assert [type(e) for e in ctx.publisher.published] == [GuardianUpdated]

    def test_missing_guardian_is_not_found(self) -> None:
        ctx = _Ctx()
        result = ctx.update.handle(
            UpdateGuardianCommand(
                tenant_id=TENANT_A, guardian_id="nope", full_name="X"
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_cross_tenant_guardian_is_not_found(self) -> None:
        """404 parity — a foreign id is indistinguishable from a missing one
        at this layer; the API's own probe answers 403 (ID-008A)."""
        ctx = _Ctx()
        guardian = ctx.guardian(tenant_id=TENANT_B)
        result = ctx.update.handle(
            UpdateGuardianCommand(
                tenant_id=TENANT_A,
                guardian_id=str(guardian.id),
                full_name="X",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"
        assert ctx.uow.commits == 0
        assert ctx.publisher.published == []

    def test_update_propagates_nothing_to_the_student_free_text(self) -> None:
        """§18.6 — "no code may synchronise the two in either direction:
        neither a trigger, nor a mapper side effect, nor a backfill". Editing
        the guardian's name leaves the linked student's free-text columns
        alone, and no event subscriber changes that."""
        ctx = _Ctx()
        student = ctx.student()
        guardian = ctx.guardian(full_name="George Byron")
        ctx.link(student, guardian)
        ctx.update.handle(
            UpdateGuardianCommand(
                tenant_id=TENANT_A,
                guardian_id=str(guardian.id),
                full_name="Renamed Entirely",
                phone="0777999",
            )
        )
        assert student.guardian_name == "Mary (free text)"
        assert student.guardian_phone == "0555-legacy"

    def test_update_touches_no_link_row(self) -> None:
        ctx = _Ctx()
        student = ctx.student()
        guardian = ctx.guardian()
        link = ctx.link(student, guardian)
        ctx.update.handle(
            UpdateGuardianCommand(
                tenant_id=TENANT_A,
                guardian_id=str(guardian.id),
                full_name="Renamed",
            )
        )
        assert link.relationship is GuardianRelationship.FATHER
        assert link.version == 1


class TestLinkGuardianToStudent:
    def _command(self, student, guardian, relationship, tenant=TENANT_A):
        return LinkGuardianToStudentCommand(
            tenant_id=tenant,
            student_id=str(student.id),
            guardian_id=str(guardian.id),
            relationship=relationship,
            created_by="user-1",
        )

    def test_happy_path_publishes_guardian_linked(self) -> None:
        ctx = _Ctx()
        student = ctx.student()
        guardian = ctx.guardian()
        result = ctx.link_handler.handle(
            self._command(student, guardian, GuardianRelationship.FATHER)
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.student_id == str(student.id)
        assert dto.guardian_id == str(guardian.id)
        assert dto.relationship == "FATHER"
        assert dto.created_by == "user-1"
        # The guardian is composed into the link at read time (a composition,
        # not a snapshot).
        assert dto.guardian is not None
        assert dto.guardian.full_name == "George Byron"
        assert ctx.uow.commits == 1
        assert [type(e) for e in ctx.publisher.published] == [
            GuardianLinkedToStudent
        ]

    def test_missing_student_is_not_found(self) -> None:
        ctx = _Ctx()
        guardian = ctx.guardian()
        result = ctx.link_handler.handle(
            LinkGuardianToStudentCommand(
                tenant_id=TENANT_A,
                student_id="nope",
                guardian_id=str(guardian.id),
                relationship=GuardianRelationship.FATHER,
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"
        assert ctx.uow.commits == 0

    def test_missing_guardian_is_not_found(self) -> None:
        ctx = _Ctx()
        student = ctx.student()
        result = ctx.link_handler.handle(
            LinkGuardianToStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                guardian_id="nope",
                relationship=GuardianRelationship.FATHER,
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_a_cross_tenant_side_cannot_be_linked(self) -> None:
        """§18.9 — "cross-tenant links are impossible by construction":
        both sides are resolved through their own tenant-scoped repositories
        before anything is written, so guessing a valid foreign id fails."""
        ctx = _Ctx()
        student = ctx.student()
        foreign = ctx.guardian(tenant_id=TENANT_B)
        result = ctx.link_handler.handle(
            self._command(student, foreign, GuardianRelationship.FATHER)
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"
        assert ctx.links.list_by_student(TENANT_A, str(student.id)) == []

        ctx_b = _Ctx()
        foreign_student = ctx_b.student(tenant_id=TENANT_B)
        local_guardian = ctx_b.guardian()
        result_b = ctx_b.link_handler.handle(
            self._command(
                foreign_student, local_guardian, GuardianRelationship.MOTHER
            )
        )
        assert result_b.is_failure
        assert result_b.error_or_none().code == "NOT_FOUND"

    def test_same_pair_same_relationship_is_conflict(self) -> None:
        ctx = _Ctx()
        student = ctx.student()
        guardian = ctx.guardian()
        command = self._command(
            student, guardian, GuardianRelationship.FATHER
        )
        assert ctx.link_handler.handle(command).is_success
        ctx.publisher.published.clear()
        result = ctx.link_handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"
        assert "already linked" in result.error_or_none().message
        assert ctx.publisher.published == []

    def test_same_pair_different_relationship_corrects_in_place(self) -> None:
        """§18.5 — "a mis-entered ``relationship`` is corrected by UPDATE",
        never a second row: the pair is the key. The correction is
        **eventless**, because §18.8's released list of four events is
        complete and a relationship-changed event is not on it."""
        ctx = _Ctx()
        student = ctx.student()
        guardian = ctx.guardian()
        first = ctx.link_handler.handle(
            self._command(student, guardian, GuardianRelationship.FATHER)
        ).unwrap()
        ctx.publisher.published.clear()

        corrected = ctx.link_handler.handle(
            self._command(student, guardian, GuardianRelationship.MOTHER)
        )
        assert corrected.is_success
        dto = corrected.unwrap()
        assert dto.id == first.id
        assert dto.relationship == "MOTHER"
        assert ctx.publisher.published == []
        assert (
            len(ctx.links.list_by_student(TENANT_A, str(student.id))) == 1
        )

    def test_two_guardians_for_one_student(self) -> None:
        ctx = _Ctx()
        student = ctx.student()
        father = ctx.guardian(full_name="George Byron")
        mother = ctx.guardian(full_name="Anne Milbanke")
        assert ctx.link_handler.handle(
            self._command(student, father, GuardianRelationship.FATHER)
        ).is_success
        assert ctx.link_handler.handle(
            self._command(student, mother, GuardianRelationship.MOTHER)
        ).is_success
        assert len(ctx.links.list_by_student(TENANT_A, str(student.id))) == 2

    def test_one_guardian_for_two_students(self) -> None:
        ctx = _Ctx()
        first = ctx.student(student_code="STU-0001")
        second = ctx.student(student_code="STU-0002")
        guardian = ctx.guardian()
        assert ctx.link_handler.handle(
            self._command(first, guardian, GuardianRelationship.FATHER)
        ).is_success
        assert ctx.link_handler.handle(
            self._command(second, guardian, GuardianRelationship.FATHER)
        ).is_success
        assert (
            len(ctx.links.list_by_guardian(TENANT_A, str(guardian.id))) == 2
        )

    def test_linking_writes_nothing_to_the_student_free_text(self) -> None:
        ctx = _Ctx()
        student = ctx.student()
        guardian = ctx.guardian()
        ctx.link_handler.handle(
            self._command(student, guardian, GuardianRelationship.FATHER)
        )
        assert student.guardian_name == "Mary (free text)"
        assert student.guardian_phone == "0555-legacy"


class TestUnlinkGuardianFromStudent:
    def test_happy_path_publishes_guardian_unlinked(self) -> None:
        ctx = _Ctx()
        student = ctx.student()
        guardian = ctx.guardian()
        ctx.link(student, guardian)
        result = ctx.unlink.handle(
            UnlinkGuardianFromStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                guardian_id=str(guardian.id),
            )
        )
        assert result.is_success
        assert result.unwrap() is True
        assert ctx.uow.commits == 1
        assert [type(e) for e in ctx.publisher.published] == [
            GuardianUnlinkedFromStudent
        ]
        assert ctx.links.list_by_student(TENANT_A, str(student.id)) == []

    def test_the_guardian_is_retained(self) -> None:
        """§18.10 item 2 — "No ``DELETE`` on ``guardians``, no cascade from
        ``students``, no orphan cleanup. An unlinked guardian row is
        retained." Unlink removes an association, never a person."""
        ctx = _Ctx()
        student = ctx.student()
        guardian = ctx.guardian()
        ctx.link(student, guardian)
        ctx.unlink.handle(
            UnlinkGuardianFromStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                guardian_id=str(guardian.id),
            )
        )
        assert (
            GetGuardianByIdHandler(ctx.guardians)
            .handle(
                GetGuardianByIdQuery(
                    tenant_id=TENANT_A, guardian_id=str(guardian.id)
                )
            )
            .is_success
        )
        assert len(ctx.guardians.list_by_tenant(TENANT_A)) == 1

    def test_unlinking_an_unlinked_pair_is_not_found(self) -> None:
        ctx = _Ctx()
        student = ctx.student()
        guardian = ctx.guardian()
        result = ctx.unlink.handle(
            UnlinkGuardianFromStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                guardian_id=str(guardian.id),
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"
        assert ctx.uow.commits == 0
        assert ctx.publisher.published == []

    def test_cross_tenant_unlink_is_not_found(self) -> None:
        ctx = _Ctx()
        student = ctx.student()
        guardian = ctx.guardian()
        ctx.link(student, guardian)
        result = ctx.unlink.handle(
            UnlinkGuardianFromStudentCommand(
                tenant_id=TENANT_B,
                student_id=str(student.id),
                guardian_id=str(guardian.id),
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"
        assert len(ctx.links.list_by_student(TENANT_A, str(student.id))) == 1

    def test_unlinking_one_guardian_leaves_the_other(self) -> None:
        ctx = _Ctx()
        student = ctx.student()
        father = ctx.guardian(full_name="George Byron")
        mother = ctx.guardian(full_name="Anne Milbanke")
        ctx.link(student, father, relationship=GuardianRelationship.FATHER)
        ctx.link(student, mother, relationship=GuardianRelationship.MOTHER)
        ctx.unlink.handle(
            UnlinkGuardianFromStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                guardian_id=str(father.id),
            )
        )
        remaining = ctx.links.list_by_student(TENANT_A, str(student.id))
        assert [link.guardian_id for link in remaining] == [str(mother.id)]


class TestGuardianReads:
    def test_get_by_id_happy_path(self) -> None:
        ctx = _Ctx()
        guardian = ctx.guardian(full_name="George Byron")
        result = GetGuardianByIdHandler(ctx.guardians).handle(
            GetGuardianByIdQuery(
                tenant_id=TENANT_A, guardian_id=str(guardian.id)
            )
        )
        assert result.is_success
        assert result.unwrap().full_name == "George Byron"

    def test_get_by_id_missing_and_cross_tenant_are_not_found(self) -> None:
        ctx = _Ctx()
        foreign = ctx.guardian(tenant_id=TENANT_B)
        handler = GetGuardianByIdHandler(ctx.guardians)
        missing = handler.handle(
            GetGuardianByIdQuery(tenant_id=TENANT_A, guardian_id="nope")
        )
        crossed = handler.handle(
            GetGuardianByIdQuery(
                tenant_id=TENANT_A, guardian_id=str(foreign.id)
            )
        )
        assert missing.error_or_none().code == "NOT_FOUND"
        assert crossed.error_or_none().code == "NOT_FOUND"

    def test_search_may_return_several_rows(self) -> None:
        """§18.10 item 1 — the read "may legitimately return several rows".
        Nothing ranks them, collapses them or declares a best match; the
        operator selects."""
        ctx = _Ctx()
        ctx.guardian(full_name="George Byron", phone="0555000111")
        ctx.guardian(full_name="George Byron", phone="0555000111")
        ctx.guardian(full_name="Anne Milbanke", phone="0666")
        result = SearchGuardiansHandler(ctx.guardians).handle(
            SearchGuardiansQuery(tenant_id=TENANT_A, term="George")
        )
        assert result.is_success
        rows = result.unwrap()
        assert len(rows) == 2
        assert {r.full_name for r in rows} == {"George Byron"}

    def test_search_is_tenant_scoped_and_honours_the_limit(self) -> None:
        ctx = _Ctx()
        ctx.guardian(tenant_id=TENANT_B, full_name="George Byron")
        for _ in range(3):
            ctx.guardian(full_name="George Byron")
        handler = SearchGuardiansHandler(ctx.guardians)
        capped = handler.handle(
            SearchGuardiansQuery(tenant_id=TENANT_A, term="George", limit=2)
        ).unwrap()
        assert len(capped) == 2
        elsewhere = handler.handle(
            SearchGuardiansQuery(tenant_id=TENANT_B, term="George")
        ).unwrap()
        assert len(elsewhere) == 1

    def test_search_matches_arabic_name_and_phone(self) -> None:
        ctx = _Ctx()
        ctx.guardian(full_name="George Byron", full_name_ar="جورج", phone="07")
        handler = SearchGuardiansHandler(ctx.guardians)
        assert (
            len(
                handler.handle(
                    SearchGuardiansQuery(tenant_id=TENANT_A, term="جورج")
                ).unwrap()
            )
            == 1
        )
        assert (
            len(
                handler.handle(
                    SearchGuardiansQuery(tenant_id=TENANT_A, term="07")
                ).unwrap()
            )
            == 1
        )

    def test_list_student_guardians_composes_the_guardian(self) -> None:
        ctx = _Ctx()
        student = ctx.student()
        father = ctx.guardian(full_name="George Byron")
        mother = ctx.guardian(full_name="Anne Milbanke")
        ctx.link(student, father, relationship=GuardianRelationship.FATHER)
        ctx.link(student, mother, relationship=GuardianRelationship.MOTHER)
        result = ListStudentGuardiansHandler(
            ctx.links, ctx.guardians, ctx.students
        ).handle(
            ListStudentGuardiansQuery(
                tenant_id=TENANT_A, student_id=str(student.id)
            )
        )
        assert result.is_success
        rows = result.unwrap()
        assert len(rows) == 2
        assert {r.guardian.full_name for r in rows} == {
            "George Byron",
            "Anne Milbanke",
        }
        assert {r.relationship for r in rows} == {"FATHER", "MOTHER"}

    def test_list_student_guardians_404s_on_a_foreign_student(self) -> None:
        ctx = _Ctx()
        foreign = ctx.student(tenant_id=TENANT_B)
        result = ListStudentGuardiansHandler(
            ctx.links, ctx.guardians, ctx.students
        ).handle(
            ListStudentGuardiansQuery(
                tenant_id=TENANT_A, student_id=str(foreign.id)
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_a_student_with_no_guardian_lists_empty(self) -> None:
        """§18.2 ruling 3 / §18.10 item 3 — the link is optional and nothing
        makes one mandatory, not even for minors."""
        ctx = _Ctx()
        student = ctx.student()
        result = ListStudentGuardiansHandler(
            ctx.links, ctx.guardians, ctx.students
        ).handle(
            ListStudentGuardiansQuery(
                tenant_id=TENANT_A, student_id=str(student.id)
            )
        )
        assert result.is_success
        assert result.unwrap() == []

    def test_list_guardian_students_answers_the_other_direction(self) -> None:
        """The read §18.6 says a ``parent_id`` column could not express: "one
        guardian for many students"."""
        ctx = _Ctx()
        first = ctx.student(student_code="STU-0001")
        second = ctx.student(student_code="STU-0002")
        guardian = ctx.guardian()
        ctx.link(first, guardian)
        ctx.link(second, guardian)
        result = ListGuardianStudentsHandler(ctx.links, ctx.guardians).handle(
            ListGuardianStudentsQuery(
                tenant_id=TENANT_A, guardian_id=str(guardian.id)
            )
        )
        assert result.is_success
        rows = result.unwrap()
        assert {r.student_id for r in rows} == {
            str(first.id),
            str(second.id),
        }
        assert all(r.guardian.id == str(guardian.id) for r in rows)

    def test_list_guardian_students_404s_on_a_foreign_guardian(self) -> None:
        ctx = _Ctx()
        foreign = ctx.guardian(tenant_id=TENANT_B)
        result = ListGuardianStudentsHandler(ctx.links, ctx.guardians).handle(
            ListGuardianStudentsQuery(
                tenant_id=TENANT_A, guardian_id=str(foreign.id)
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestSiblingDerivation:
    def _handler(self, ctx: _Ctx) -> ListSiblingsHandler:
        return ListSiblingsHandler(ctx.links, ctx.students)

    def test_students_sharing_a_guardian_are_siblings(self) -> None:
        ctx = _Ctx()
        ada = ctx.student(student_code="STU-0001")
        allegra = ctx.student(student_code="STU-0002")
        guardian = ctx.guardian()
        ctx.link(ada, guardian)
        ctx.link(allegra, guardian)
        result = self._handler(ctx).handle(
            ListSiblingsQuery(tenant_id=TENANT_A, student_id=str(ada.id))
        )
        assert result.is_success
        siblings = result.unwrap()
        assert [s.id for s in siblings] == [str(allegra.id)]

    def test_the_answer_is_ordinary_student_dtos(self) -> None:
        """No ``Sibling`` type is introduced — that is the point of §18.6's
        "no ``Sibling`` entity"."""
        ctx = _Ctx()
        ada = ctx.student(student_code="STU-0001")
        allegra = ctx.student(student_code="STU-0002")
        guardian = ctx.guardian()
        ctx.link(ada, guardian)
        ctx.link(allegra, guardian)
        siblings = (
            self._handler(ctx)
            .handle(
                ListSiblingsQuery(tenant_id=TENANT_A, student_id=str(ada.id))
            )
            .unwrap()
        )
        assert all(isinstance(s, StudentDTO) for s in siblings)
        assert siblings[0].student_code == "STU-0002"

    def test_no_shared_guardian_means_no_siblings(self) -> None:
        ctx = _Ctx()
        ada = ctx.student(student_code="STU-0001")
        stranger = ctx.student(student_code="STU-0002")
        ctx.link(ada, ctx.guardian(full_name="A"))
        ctx.link(stranger, ctx.guardian(full_name="B"))
        assert (
            self._handler(ctx)
            .handle(
                ListSiblingsQuery(tenant_id=TENANT_A, student_id=str(ada.id))
            )
            .unwrap()
            == []
        )

    def test_a_student_with_no_guardian_has_no_siblings(self) -> None:
        ctx = _Ctx()
        ada = ctx.student()
        assert (
            self._handler(ctx)
            .handle(
                ListSiblingsQuery(tenant_id=TENANT_A, student_id=str(ada.id))
            )
            .unwrap()
            == []
        )

    def test_two_shared_guardians_yield_one_distinct_sibling(self) -> None:
        ctx = _Ctx()
        ada = ctx.student(student_code="STU-0001")
        allegra = ctx.student(student_code="STU-0002")
        father = ctx.guardian(full_name="George Byron")
        mother = ctx.guardian(full_name="Anne Milbanke")
        for student in (ada, allegra):
            ctx.link(
                student, father, relationship=GuardianRelationship.FATHER
            )
            ctx.link(
                student, mother, relationship=GuardianRelationship.MOTHER
            )
        siblings = (
            self._handler(ctx)
            .handle(
                ListSiblingsQuery(tenant_id=TENANT_A, student_id=str(ada.id))
            )
            .unwrap()
        )
        assert [s.id for s in siblings] == [str(allegra.id)]

    def test_half_siblings_sharing_one_guardian_appear(self) -> None:
        """Sharing *either* guardian is enough, and no rule distinguishes a
        half-sibling — the primary sources describe siblings as "students
        sharing a guardian" and nothing finer."""
        ctx = _Ctx()
        ada = ctx.student(student_code="STU-0001")
        other = ctx.student(student_code="STU-0002")
        shared = ctx.guardian(full_name="George Byron")
        ctx.link(ada, shared)
        ctx.link(other, shared)
        ctx.link(ada, ctx.guardian(full_name="Anne Milbanke"))
        siblings = (
            self._handler(ctx)
            .handle(
                ListSiblingsQuery(tenant_id=TENANT_A, student_id=str(ada.id))
            )
            .unwrap()
        )
        assert [s.id for s in siblings] == [str(other.id)]

    def test_siblings_do_not_cross_tenants(self) -> None:
        ctx = _Ctx()
        ada = ctx.student(student_code="STU-0001")
        elsewhere = ctx.student(tenant_id=TENANT_B, student_code="STU-0002")
        guardian = ctx.guardian()
        ctx.link(ada, guardian)
        ctx.link(elsewhere, guardian, tenant_id=TENANT_B)
        assert (
            self._handler(ctx)
            .handle(
                ListSiblingsQuery(tenant_id=TENANT_A, student_id=str(ada.id))
            )
            .unwrap()
            == []
        )

    def test_missing_or_foreign_subject_is_not_found(self) -> None:
        ctx = _Ctx()
        foreign = ctx.student(tenant_id=TENANT_B)
        handler = self._handler(ctx)
        assert (
            handler.handle(
                ListSiblingsQuery(tenant_id=TENANT_A, student_id="nope")
            )
            .error_or_none()
            .code
            == "NOT_FOUND"
        )
        assert (
            handler.handle(
                ListSiblingsQuery(
                    tenant_id=TENANT_A, student_id=str(foreign.id)
                )
            )
            .error_or_none()
            .code
            == "NOT_FOUND"
        )

    def test_the_derivation_is_recomputed_and_caches_nothing(self) -> None:
        """§18.6 — "no stored count, no cached sibling list". Linking a third
        student changes the answer on the very next call, with no
        invalidation step anywhere."""
        ctx = _Ctx()
        ada = ctx.student(student_code="STU-0001")
        allegra = ctx.student(student_code="STU-0002")
        guardian = ctx.guardian()
        ctx.link(ada, guardian)
        ctx.link(allegra, guardian)
        handler = self._handler(ctx)
        query = ListSiblingsQuery(tenant_id=TENANT_A, student_id=str(ada.id))
        assert len(handler.handle(query).unwrap()) == 1
        third = ctx.student(student_code="STU-0003")
        ctx.link(third, guardian)
        assert len(handler.handle(query).unwrap()) == 2
        # And the read is idempotent: it writes nothing.
        assert len(handler.handle(query).unwrap()) == 2
        assert ctx.uow.commits == 0

    def test_a_sibling_dto_carries_no_financial_field(self) -> None:
        """§18.7 — the structural answer stops at structure. Family billing
        and the sibling discount stay NOT_DECIDED (OD-8, GD-12, E-14,
        GOV-10), so nothing on the returned rows anticipates them."""
        ctx = _Ctx()
        ada = ctx.student(student_code="STU-0001")
        allegra = ctx.student(student_code="STU-0002")
        guardian = ctx.guardian()
        ctx.link(ada, guardian)
        ctx.link(allegra, guardian)
        sibling = (
            self._handler(ctx)
            .handle(
                ListSiblingsQuery(tenant_id=TENANT_A, student_id=str(ada.id))
            )
            .unwrap()[0]
        )
        for forbidden in (
            "payer",
            "billing",
            "account",
            "balance",
            "discount",
            "invoice",
            "fee",
            "sibling_count",
            "family_id",
            "household",
        ):
            assert not any(
                forbidden in field for field in vars(sibling)
            ), forbidden
