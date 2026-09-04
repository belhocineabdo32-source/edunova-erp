"""BCMP-009 (Subjects BC) — application-layer tests (ADR-036 §5/§6).

Covers: the ratified command surface (CreateSubject / UpdateSubject),
the code/name uniqueness invariants (409 — legacy
``SubjectAlreadyExistsException`` parity), the deactivate-guard (ADR-036
R-3/R-4 — live references from non-terminal enrollments or any group ->
409; delete is replaced by guarded deactivation, ADR-036 R-1), the
reactivation edge (no guard), post-commit event publication
(SubjectCreated/SubjectUpdated/SubjectDeactivated/SubjectActivated),
tenant parity guards (cross-tenant reads/writes -> 404), and the
ratified queries.
"""

from __future__ import annotations


from app.application.event_publisher import EventPublisher
from app.application.subject.commands import (
    CreateSubjectCommand,
    UpdateSubjectCommand,
)
from app.application.subject.handlers import (
    CreateSubjectHandler,
    GetSubjectByIdHandler,
    ListSubjectsHandler,
    UpdateSubjectHandler,
)
from app.application.subject.queries import (
    GetSubjectByIdQuery,
    ListSubjectsQuery,
)
from app.domains.subject.entities.subject import Subject
from app.domains.subject.events.subject_activated import SubjectActivated
from app.domains.subject.events.subject_created import SubjectCreated
from app.domains.subject.events.subject_deactivated import SubjectDeactivated
from app.domains.subject.events.subject_updated import SubjectUpdated
from app.domains.subject.identifiers import SubjectId
from app.domains.subject.repositories import SubjectRepository

TENANT_A = "school-a"
TENANT_B = "school-b"


class _FakeSubjectRepo(SubjectRepository):
    """In-memory SubjectRepository (application-test scope) — mirrors
    the certified SqlAlchemy semantics: tenant-scoped reads, code/name
    uniqueness, and the reference-count probe."""

    def __init__(self) -> None:
        self._rows: dict[str, Subject] = {}
        self._references: dict[str, int] = {}
        self._scope: str | None = None

    def scoped(self, tenant_id: str) -> "_FakeSubjectRepo":
        clone = _FakeSubjectRepo()
        clone._rows = self._rows
        clone._references = self._references
        clone._scope = tenant_id
        return clone

    def get_by_id(self, id: SubjectId):
        row = self._rows.get(str(id))
        if row is not None and row.tenant_id != self._scope:
            return None
        return row

    def exists_by_id(self, id: SubjectId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str):
        return [s for s in self._rows.values() if s.tenant_id == tenant_id]

    def find_by_code(self, tenant_id: str, code: str):
        for s in self._rows.values():
            if s.tenant_id == tenant_id and s.code == code:
                return s
        return None

    def find_by_name(self, tenant_id: str, name: str):
        for s in self._rows.values():
            if s.tenant_id == tenant_id and s.name == name:
                return s
        return None

    def count_references(self, tenant_id: str, subject_id: str) -> int:
        return self._references.get(subject_id, 0)

    def add(self, subject: Subject) -> None:
        if self._scope is None:
            raise ValueError("add() requires a tenant_id")
        self._rows[str(subject.id)] = subject

    def update(self, subject: Subject) -> None:
        if self._scope is None:
            raise ValueError("update() requires a tenant_id")
        self._rows[str(subject.id)] = subject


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

    def subscribe(self, handler) -> None:
        pass


def _repo(tenant: str = TENANT_A) -> _FakeSubjectRepo:
    return _FakeSubjectRepo().scoped(tenant)


def _create_handler(repo, uow, publisher):
    return CreateSubjectHandler(repo, uow, publisher)


def _update_handler(repo, uow, publisher):
    return UpdateSubjectHandler(repo, uow, publisher)


def _seed_subject(repo: _FakeSubjectRepo, **kw) -> Subject:
    subject = Subject.create(
        tenant_id=kw.pop("tenant_id", TENANT_A),
        code=kw.pop("code", "MATH"),
        name=kw.pop("name", "Mathematics"),
        **kw,
    )
    repo.add(subject)
    subject.pull_events()
    return subject


class TestCreateSubject:
    def test_happy_path(self) -> None:
        repo = _repo()
        uow = _FakeUoW()
        publisher = _FakePublisher()
        result = _create_handler(repo, uow, publisher).handle(
            CreateSubjectCommand(
                tenant_id=TENANT_A,
                code="PHY",
                name="Physics",
                description="Mechanics",
                display_order=2,
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.tenant_id == TENANT_A
        assert dto.code == "PHY"
        assert dto.is_active is True
        assert uow.commits == 1
        assert len(publisher.published) == 1
        assert isinstance(publisher.published[0], SubjectCreated)
        assert publisher.published[0].tenant_id == TENANT_A

    def test_duplicate_code_is_conflict(self) -> None:
        repo = _repo()
        _seed_subject(repo)
        result = _create_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            CreateSubjectCommand(tenant_id=TENANT_A, code="MATH", name="X")
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_duplicate_name_is_conflict(self) -> None:
        repo = _repo()
        _seed_subject(repo)
        result = _create_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            CreateSubjectCommand(tenant_id=TENANT_A, code="X", name="Mathematics")
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_same_code_in_other_tenant_is_allowed(self) -> None:
        repo = _repo()
        _seed_subject(repo)
        result = _create_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            CreateSubjectCommand(tenant_id=TENANT_B, code="MATH", name="Math")
        )
        assert result.is_success


class TestUpdateSubject:
    def test_field_update_publishes_subject_updated(self) -> None:
        repo = _repo()
        subject = _seed_subject(repo)
        uow = _FakeUoW()
        publisher = _FakePublisher()
        result = _update_handler(repo, uow, publisher).handle(
            UpdateSubjectCommand(
                tenant_id=TENANT_A,
                subject_id=str(subject.id),
                name="Applied Mathematics",
                display_order=7,
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.name == "Applied Mathematics"
        assert dto.display_order == 7
        assert len(publisher.published) == 1
        assert isinstance(publisher.published[0], SubjectUpdated)

    def test_update_preserves_canonical_token(self) -> None:
        # RATIFIED (2026-08-19): changing subject.code/name must never
        # change the canonical Group-code token; the update command has no
        # token field by design (system-managed).
        repo = _repo()
        subject = _seed_subject(repo, code="Eng", name="English", token="EN")
        result = _update_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            UpdateSubjectCommand(
                tenant_id=TENANT_A, subject_id=str(subject.id), code="EG1",
                name="English Advanced",
            )
        )
        assert result.is_success
        updated = repo.get_by_id(subject.id)
        assert updated is not None
        assert updated.code == "EG1"
        assert updated.name == "English Advanced"
        assert updated.token == "EN"

    def test_update_duplicate_code_is_conflict(self) -> None:
        repo = _repo()
        _seed_subject(repo, code="MATH", name="Mathematics")
        other = _seed_subject(repo, code="PHY", name="Physics")
        result = _update_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            UpdateSubjectCommand(
                tenant_id=TENANT_A, subject_id=str(other.id), code="MATH"
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_update_missing_subject_is_not_found(self) -> None:
        repo = _repo()
        result = _update_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            UpdateSubjectCommand(tenant_id=TENANT_A, subject_id="nope", name="X")
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_cross_tenant_update_is_not_found(self) -> None:
        repo = _repo()
        subject = _seed_subject(repo)
        result = _update_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            UpdateSubjectCommand(
                tenant_id=TENANT_B, subject_id=str(subject.id), name="X"
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestDeactivateGuard:
    def test_deactivate_happy_path(self) -> None:
        repo = _repo()
        subject = _seed_subject(repo)
        publisher = _FakePublisher()
        result = _update_handler(repo, _FakeUoW(), publisher).handle(
            UpdateSubjectCommand(
                tenant_id=TENANT_A, subject_id=str(subject.id), is_active=False
            )
        )
        assert result.is_success
        assert result.unwrap().is_active is False
        assert len(publisher.published) == 1
        assert isinstance(publisher.published[0], SubjectDeactivated)

    def test_deactivate_guarded_when_referenced(self) -> None:
        repo = _repo()
        subject = _seed_subject(repo)
        repo._references[str(subject.id)] = 2
        result = _update_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            UpdateSubjectCommand(
                tenant_id=TENANT_A, subject_id=str(subject.id), is_active=False
            )
        )
        assert result.is_failure
        error = result.error_or_none()
        assert error.code == "CONFLICT"
        assert "referenced" in error.message

    def test_reactivate_is_unrestrained(self) -> None:
        repo = _repo()
        subject = _seed_subject(repo)
        subject.deactivate()
        repo.update(subject)
        subject.pull_events()
        publisher = _FakePublisher()
        result = _update_handler(repo, _FakeUoW(), publisher).handle(
            UpdateSubjectCommand(
                tenant_id=TENANT_A, subject_id=str(subject.id), is_active=True
            )
        )
        assert result.is_success
        assert result.unwrap().is_active is True
        assert len(publisher.published) == 1
        assert isinstance(publisher.published[0], SubjectActivated)

    def test_deactivate_combined_with_field_edit_emits_both_events(
        self,
    ) -> None:
        repo = _repo()
        subject = _seed_subject(repo)
        publisher = _FakePublisher()
        result = _update_handler(repo, _FakeUoW(), publisher).handle(
            UpdateSubjectCommand(
                tenant_id=TENANT_A,
                subject_id=str(subject.id),
                name="Renamed",
                is_active=False,
            )
        )
        assert result.is_success
        assert result.unwrap().name == "Renamed"
        assert result.unwrap().is_active is False
        assert [type(e) for e in publisher.published] == [
            SubjectUpdated,
            SubjectDeactivated,
        ]

    def test_noop_state_emits_no_events(self) -> None:
        repo = _repo()
        subject = _seed_subject(repo)
        publisher = _FakePublisher()
        result = _update_handler(repo, _FakeUoW(), publisher).handle(
            UpdateSubjectCommand(
                tenant_id=TENANT_A, subject_id=str(subject.id), is_active=True
            )
        )
        assert result.is_success
        assert result.unwrap().is_active is True
        assert publisher.published == []


class TestQueries:
    def test_list_returns_tenant_subjects(self) -> None:
        repo = _repo()
        _seed_subject(repo, code="MATH", name="Mathematics")
        _seed_subject(repo, code="PHY", name="Physics")
        result = ListSubjectsHandler(repo).handle(
            ListSubjectsQuery(tenant_id=TENANT_A)
        )
        assert result.is_success
        assert {d.code for d in result.unwrap()} == {"MATH", "PHY"}

    def test_get_by_id_happy_path(self) -> None:
        repo = _repo()
        subject = _seed_subject(repo)
        result = GetSubjectByIdHandler(repo).handle(
            GetSubjectByIdQuery(
                tenant_id=TENANT_A, subject_id=str(subject.id)
            )
        )
        assert result.is_success
        assert result.unwrap().code == "MATH"

    def test_get_by_id_missing_is_not_found(self) -> None:
        repo = _repo()
        result = GetSubjectByIdHandler(repo).handle(
            GetSubjectByIdQuery(tenant_id=TENANT_A, subject_id="nope")
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_get_by_id_cross_tenant_is_not_found(self) -> None:
        repo = _repo()
        subject = _seed_subject(repo)
        result = GetSubjectByIdHandler(repo).handle(
            GetSubjectByIdQuery(
                tenant_id=TENANT_B, subject_id=str(subject.id)
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"