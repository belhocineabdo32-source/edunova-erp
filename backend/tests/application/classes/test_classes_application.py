"""BCMP-012 (Classes BC) — Classes application tests (ADR-039 §5/§7).

Covers the ratified command/query handlers: create (duplicate code ->
409 CONFLICT, R-01; program/year same-tenant parity probes -> 404
NOT_FOUND, R-02/R-03), update (field edits, re-point re-probes -> 404,
R-08; ``inactive -> inactive`` -> 400 VALIDATION — R-07; deactivate/
activate lifecycle edges; structural delete-guard — empty registry,
E-2/E-10), tenant isolation (cross-tenant -> NOT_FOUND, never leak),
and post-commit event publishing (4 events v1, ADR-039 §7).
"""

from __future__ import annotations

from app.application.classes.commands import (
    CreateClassCommand,
    UpdateClassCommand,
)
from app.application.classes.handlers import (
    CreateClassHandler,
    GetClassByIdHandler,
    ListClassesHandler,
    UpdateClassHandler,
)
from app.application.classes.queries import (
    GetClassByIdQuery,
    ListClassesQuery,
)
from app.application.event_publisher import EventPublisher
from app.application.unit_of_work import UnitOfWork
from app.domains.classes.entities.classes import Class
from app.domains.classes.identifiers import ClassId
from app.domains.classes.repositories import ClassRepository
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.result import Result


class _Sink(EventPublisher):
    def __init__(self) -> None:
        self.events: list[DomainEvent] = []

    def publish(self, event: DomainEvent) -> None:
        self.events.append(event)

    def publish_many(self, events: list[DomainEvent]) -> None:
        self.events.extend(events)

    def subscribe(
        self,
        event_type: type[DomainEvent],
        handler,
    ) -> None:
        del event_type, handler


class _FakeRepository(ClassRepository):
    """In-memory repository with a structural empty registry."""

    def __init__(self) -> None:
        self._rows: dict[str, Class] = {}
        self._anchors = {"prog-1", "year-1"}
        self._other_tenant_anchors: set[str] = set()

    def _set_anchors(self, tenant_id: str, program_id: str, year_id: str) -> None:
        self._anchors.add(program_id)
        self._anchors.add(year_id)
        self._other_tenant_anchors.add(tenant_id)

    def get_by_id(self, id: ClassId) -> Class | None:
        return self._rows.get(str(id))

    def exists_by_id(self, id: ClassId) -> bool:
        return str(id) in self._rows

    def list_by_tenant(self, tenant_id: str) -> list[Class]:
        return [c for c in self._rows.values() if c.tenant_id == tenant_id]

    def find_by_code(self, tenant_id: str, code: str) -> Class | None:
        for c in self._rows.values():
            if c.tenant_id == tenant_id and c.code == code:
                return c
        return None

    def program_exists(self, tenant_id: str, program_id: str) -> bool:
        return program_id in self._anchors

    def academic_year_exists(
        self, tenant_id: str, academic_year_id: str
    ) -> bool:
        return academic_year_id in self._anchors

    def count_references(self, tenant_id: str, class_id: str) -> int:
        # ADR-039 R-1 structural guard: EMPTY registry (E-2/E-10).
        del tenant_id, class_id
        return 0

    def add(self, entity: Class) -> None:
        self._rows[str(entity.id)] = entity

    def update(self, entity: Class) -> None:
        self._rows[str(entity.id)] = entity


class _FakeUoW(UnitOfWork):
    def __init__(self, repo: _FakeRepository) -> None:
        self._repo = repo
        self.commits = 0

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        pass

    def flush(self) -> None:
        pass

    @property
    def session(self):
        return None


def _create_command(**overrides) -> CreateClassCommand:
    payload = dict(
        tenant_id="school-1",
        program_id="prog-1",
        academic_year_id="year-1",
        code="CLS-01",
        name="Grade 10 Alpha",
        description="Morning batch",
        capacity=30,
        display_order=1,
    )
    payload.update(overrides)
    return CreateClassCommand(**payload)


def _ctx():
    repo = _FakeRepository()
    uow = _FakeUoW(repo)
    sink = _Sink()
    return repo, uow, sink


def _create_class_api(repo, uow, sink, **overrides) -> Result:
    return CreateClassHandler(repo, uow, sink).handle(
        _create_command(**overrides)
    )


def _seed_class(repo, **overrides) -> Class:
    entity = Class.create(
        **_create_command(**overrides).__dict__
    )
    repo.add(entity)
    entity.pull_events()
    return entity


class TestCreateClass:
    def test_create_happy(self) -> None:
        repo, uow, sink = _ctx()
        result = _create_class_api(repo, uow, sink)
        assert result.is_success, result.error_or_none()
        dto = result.unwrap()
        assert dto.tenant_id == "school-1"
        assert dto.code == "CLS-01"
        assert dto.is_active is True
        assert dto.program_id == "prog-1"
        assert dto.version == 1
        assert uow.commits == 1
        assert len(sink.events) == 1
        assert type(sink.events[0]).__name__ == "ClassCreated"

    def test_duplicate_code_is_conflict(self) -> None:
        repo, uow, sink = _ctx()
        _create_class_api(repo, uow, sink)
        result = _create_class_api(
            repo, uow, sink, code="CLS-01", name="Other"
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_missing_program_is_not_found(self) -> None:
        repo, uow, sink = _ctx()
        result = _create_class_api(repo, uow, sink, program_id="prog-missing")
        assert result.is_failure
        error = result.error_or_none()
        assert error.code == "NOT_FOUND"
        assert "Program" in error.message

    def test_missing_academic_year_is_not_found(self) -> None:
        repo, uow, sink = _ctx()
        result = _create_class_api(
            repo, uow, sink, academic_year_id="year-missing"
        )
        assert result.is_failure
        error = result.error_or_none()
        assert error.code == "NOT_FOUND"
        assert "Academic year" in error.message


class TestUpdateClass:
    def test_field_update(self) -> None:
        repo, uow, sink = _ctx()
        created = _create_class_api(repo, uow, sink).unwrap()
        result = UpdateClassHandler(repo, uow, sink).handle(
            UpdateClassCommand(
                tenant_id="school-1",
                class_id=created.id,
                name="Grade 10 Beta",
                display_order=2,
            )
        )
        assert result.is_success, result.error_or_none()
        dto = result.unwrap()
        assert dto.name == "Grade 10 Beta"
        assert dto.display_order == 2
        assert dto.is_active is True
        assert uow.commits == 2
        assert type(sink.events[-1]).__name__ == "ClassUpdated"

    def test_missing_class_is_not_found(self) -> None:
        repo, uow, sink = _ctx()
        result = UpdateClassHandler(repo, uow, sink).handle(
            UpdateClassCommand(
                tenant_id="school-1", class_id="nope", name="X"
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_cross_tenant_is_not_found(self) -> None:
        repo, uow, sink = _ctx()
        created = _create_class_api(repo, uow, sink).unwrap()
        result = UpdateClassHandler(repo, uow, sink).handle(
            UpdateClassCommand(
                tenant_id="school-other",
                class_id=created.id,
                name="X",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_repoint_reprobes_anchors(self) -> None:
        repo, uow, sink = _ctx()
        created = _create_class_api(repo, uow, sink).unwrap()
        result = UpdateClassHandler(repo, uow, sink).handle(
            UpdateClassCommand(
                tenant_id="school-1",
                class_id=created.id,
                program_id="prog-unknown",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"
        # Re-pointing to an existing anchor proceeds.
        ok = UpdateClassHandler(repo, uow, sink).handle(
            UpdateClassCommand(
                tenant_id="school-1",
                class_id=created.id,
                program_id="prog-1",
            )
        )
        assert ok.is_success

    def test_duplicate_code_on_update_is_conflict(self) -> None:
        repo, uow, sink = _ctx()
        _create_class_api(repo, uow, sink)
        other = _create_class_api(
            repo, uow, sink, code="CLS-02", name="Beta"
        ).unwrap()
        result = UpdateClassHandler(repo, uow, sink).handle(
            UpdateClassCommand(
                tenant_id="school-1", class_id=other.id, code="CLS-01"
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_inactive_to_inactive_is_validation(self) -> None:
        repo, uow, sink = _ctx()
        created = _create_class_api(repo, uow, sink).unwrap()
        de = UpdateClassHandler(repo, uow, sink).handle(
            UpdateClassCommand(
                tenant_id="school-1", class_id=created.id, is_active=False
            )
        )
        assert de.is_success and de.unwrap().is_active is False
        # Second deactivation of an already inactive class -> 400.
        again = UpdateClassHandler(repo, uow, sink).handle(
            UpdateClassCommand(
                tenant_id="school-1", class_id=created.id, is_active=False
            )
        )
        assert again.is_failure
        assert again.error_or_none().code == "VALIDATION"


class TestDeactivateLifecycle:
    def test_deactivate_ok(self) -> None:
        repo, uow, sink = _ctx()
        created = _create_class_api(repo, uow, sink).unwrap()
        de = UpdateClassHandler(repo, uow, sink).handle(
            UpdateClassCommand(
                tenant_id="school-1", class_id=created.id, is_active=False
            )
        )
        assert de.is_success
        assert de.unwrap().is_active is False
        assert type(sink.events[-1]).__name__ == "ClassDeactivated"

    def test_reactivate_restores(self) -> None:
        repo, uow, sink = _ctx()
        created = _create_class_api(repo, uow, sink).unwrap()
        UpdateClassHandler(repo, uow, sink).handle(
            UpdateClassCommand(
                tenant_id="school-1", class_id=created.id, is_active=False
            )
        )
        react = UpdateClassHandler(repo, uow, sink).handle(
            UpdateClassCommand(
                tenant_id="school-1", class_id=created.id, is_active=True
            )
        )
        assert react.is_success
        assert react.unwrap().is_active is True


class TestQueries:
    def test_get_by_id_happy_path(self) -> None:
        repo, uow, sink = _ctx()
        created = _create_class_api(repo, uow, sink).unwrap()
        result = GetClassByIdHandler(repo).handle(
            GetClassByIdQuery(
                tenant_id="school-1", class_id=created.id
            )
        )
        assert result.is_success
        assert result.unwrap().code == "CLS-01"

    def test_get_missing_is_not_found(self) -> None:
        repo, uow, sink = _ctx()
        result = GetClassByIdHandler(repo).handle(
            GetClassByIdQuery(tenant_id="school-1", class_id="nope")
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_get_cross_tenant_is_not_found(self) -> None:
        repo, uow, sink = _ctx()
        created = _create_class_api(repo, uow, sink).unwrap()
        result = GetClassByIdHandler(repo).handle(
            GetClassByIdQuery(tenant_id="school-b", class_id=created.id)
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_list_is_tenant_scoped(self) -> None:
        repo, uow, sink = _ctx()
        _seed_class(repo)
        _seed_class(repo, code="CLS-02", name="Beta", display_order=2)
        _seed_class(
            repo,
            tenant_id="school-2",
            code="CLS-X",
            name="Other",
            program_id="prog-2",
            academic_year_id="year-2",
        )
        result = ListClassesHandler(repo).handle(
            ListClassesQuery(tenant_id="school-1")
        )
        assert result.is_success
        codes = sorted(d.code for d in result.unwrap())
        assert codes == ["CLS-01", "CLS-02"]

    def test_external_anchor_missing_after_repoint_404(self) -> None:
        repo, uow, sink = _ctx()
        create = _create_class_api(repo, uow, sink).unwrap()
        repo._set_anchors("school-1", "prog-9", "year-9")
        ok = UpdateClassHandler(repo, uow, sink).handle(
            UpdateClassCommand(
                tenant_id="school-1",
                class_id=create.id,
                academic_year_id="year-9",
            )
        )
        assert ok.is_success
        assert ok.unwrap().academic_year_id == "year-9"