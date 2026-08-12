"""BCMP-015 (Teacher BC) — Teacher application tests (ADR-041 §11/§17).

Covers the ratified command/query handlers: create (duplicate employee
code -> 409 CONFLICT), update (field edits; ``inactive -> inactive`` ->
400 VALIDATION — RT-8; deactivate/reactivate lifecycle edges with the
Identity coordination — RT-2/RT-5; fail-closed ordering; idempotent
skip on already-SUSPENDED/ACTIVE principals; identity failure
propagation), tenant isolation (cross-tenant -> NOT_FOUND, never
leak), post-commit event publishing (4 events v1, ADR-041 §17), and
the paged list query (legacy page/page_size/search parity).
"""

from __future__ import annotations

from decimal import Decimal

from app.application.event_publisher import EventPublisher
from app.application.identity.commands import (
    DeactivateUserCommand,
    ReactivateUserCommand,
)
from app.application.teachers.commands import (
    CreateTeacherCommand,
    UpdateTeacherCommand,
)
from app.application.teachers.handlers import (
    CreateTeacherHandler,
    GetTeacherByIdHandler,
    ListTeachersHandler,
    UpdateTeacherHandler,
)
from app.application.teachers.queries import (
    GetTeacherByIdQuery,
    ListTeachersQuery,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.result import Result
from app.domains.teachers.entities.teacher import Teacher
from app.domains.teachers.identifiers import TeacherId
from app.domains.teachers.repositories import TeacherRepository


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


class _FakeUoW(UnitOfWork):
    def __init__(self) -> None:
        self.commits = 0

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        pass

    def flush(self) -> None:
        pass


class _FakeTeacherRepository(TeacherRepository):
    def __init__(self) -> None:
        self._rows: dict[str, Teacher] = {}

    def _store(self, entity: Teacher) -> None:
        # Deep-copy on write — mirrors the real mapper's row round-trip
        # (the handler's in-memory mutations must NOT leak into the
        # stored aggregate before a successful commit).
        import copy

        self._rows[str(entity.id)] = copy.deepcopy(entity)

    def get_by_id(self, id: TeacherId) -> Teacher | None:
        import copy

        stored = self._rows.get(str(id))
        return copy.deepcopy(stored) if stored is not None else None

    def exists_by_id(self, id: TeacherId) -> bool:
        return str(id) in self._rows

    def list_by_tenant(
        self,
        tenant_id: str,
        *,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
    ) -> tuple[list[Teacher], int]:
        rows = sorted(
            (t for t in self._rows.values() if t.tenant_id == tenant_id),
            key=lambda t: t.employee_code,
        )
        if search:
            rows = [
                t
                for t in rows
                if search.lower() in t.employee_code.lower()
                or search.lower() in t.email.lower()
            ]
        total = len(rows)
        start = (page - 1) * page_size
        return rows[start : start + page_size], total

    def find_by_employee_code(
        self, tenant_id: str, employee_code: str
    ) -> Teacher | None:
        for t in self._rows.values():
            if t.tenant_id == tenant_id and t.employee_code == employee_code:
                return t
        return None

    def add(self, entity: Teacher) -> None:
        self._store(entity)

    def update(self, entity: Teacher) -> None:
        self._store(entity)


class _FakePrincipal:
    def __init__(self, user_id: str, status: str) -> None:
        self.id = user_id
        self.status = status


class _FakeIdentityUserRepository:
    def __init__(self, principals: dict[str, _FakePrincipal]) -> None:
        self._principals = principals  # keyed by email

    def get_by_email(self, email) -> _FakePrincipal | None:
        return self._principals.get(str(email))


class _FakeDeactivateHandler:
    def __init__(self) -> None:
        self.calls: list[DeactivateUserCommand] = []
        self.failure = None

    def handle(self, command: DeactivateUserCommand):
        self.calls.append(command)
        if self.failure is not None:
            return Result.failure(self.failure)
        return Result.success(None)


class _FakeReactivateHandler:
    def __init__(self) -> None:
        self.calls: list[ReactivateUserCommand] = []
        self.failure = None

    def handle(self, command: ReactivateUserCommand):
        self.calls.append(command)
        if self.failure is not None:
            return Result.failure(self.failure)
        return Result.success(None)


def _make(
    repo: _FakeTeacherRepository,
    sink: _Sink,
    principals: dict[str, _FakePrincipal] | None = None,
):
    uow = _FakeUoW()
    deactivate = _FakeDeactivateHandler()
    reactivate = _FakeReactivateHandler()
    identity_repo = _FakeIdentityUserRepository(principals or {})
    update_handler = UpdateTeacherHandler(
        repo,
        uow,
        sink,
        deactivate,  # type: ignore[arg-type]
        reactivate,  # type: ignore[arg-type]
        identity_repo,  # type: ignore[arg-type]
    )
    return uow, deactivate, reactivate, update_handler


def _create_teacher(
    repo: _FakeTeacherRepository,
    *,
    tenant_id: str = "school-1",
    employee_code: str = "T-001",
    email: str = "t001@example.com",
    teacher_id: str = "t1",
) -> Teacher:
    entity = Teacher.create(
        tenant_id=tenant_id,
        user_id="user-anchor-1",
        employee_code=employee_code,
        first_name="First",
        last_name="Teacher",
        email=email,
        salary=Decimal("80000.00"),
        teacher_id=TeacherId(teacher_id),
    )
    entity._base_version = 0  # fresh aggregate reads at base 0
    repo.add(entity)
    entity.pull_events()
    return repo.get_by_id(entity.id)


class TestCreateTeacher:
    def test_creates_and_publishes(self) -> None:
        repo = _FakeTeacherRepository()
        sink = _Sink()
        uow = _FakeUoW()
        handler = CreateTeacherHandler(repo, uow, sink)

        result = handler.handle(
            CreateTeacherCommand(
                tenant_id="school-1",
                user_id="user-anchor-1",
                employee_code="T-001",
                first_name="First",
                last_name="Teacher",
                email="t001@example.com",
                salary=Decimal("80000.00"),
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.tenant_id == "school-1"
        assert dto.user_id == "user-anchor-1"
        assert dto.employee_code == "T-001"
        assert dto.is_active is True
        assert uow.commits == 1
        assert len(sink.events) == 1
        assert sink.events[0].aggregate_type == "Teacher"  # type: ignore[attr-defined]

    def test_duplicate_employee_code_returns_conflict(self) -> None:
        repo = _FakeTeacherRepository()
        sink = _Sink()
        handler = CreateTeacherHandler(repo, _FakeUoW(), sink)
        _create_teacher(repo)

        result = handler.handle(
            CreateTeacherCommand(
                tenant_id="school-1",
                user_id="user-anchor-2",
                employee_code="T-001",
                first_name="Second",
                last_name="Teacher",
                email="t002@example.com",
            )
        )
        assert result.is_failure
        failure = result.error_or_none()
        assert failure is not None
        assert failure.code == "CONFLICT"
        assert "T-001" in failure.message
        assert len(repo._rows) == 1  # nothing persisted
        assert sink.events == []

    def test_same_code_different_tenant_is_allowed(self) -> None:
        """employee_code uniqueness is tenant-scoped (the PG unique index
        is a legacy tenant-global artifact; the application contract is
        per-tenant parity with the legacy school-scoped service)."""
        repo = _FakeTeacherRepository()
        handler = CreateTeacherHandler(repo, _FakeUoW(), _Sink())
        _create_teacher(repo, tenant_id="school-1")

        result = handler.handle(
            CreateTeacherCommand(
                tenant_id="school-2",
                user_id="user-anchor-2",
                employee_code="T-001",
                first_name="Second",
                last_name="Teacher",
                email="t002@example.com",
            )
        )
        assert result.is_success


class TestUpdateTeacher:
    def test_field_edit(self) -> None:
        repo = _FakeTeacherRepository()
        sink = _Sink()
        uow, _deactivate, _reactivate, handler = _make(repo, sink)
        _create_teacher(repo)

        result = handler.handle(
            UpdateTeacherCommand(
                tenant_id="school-1",
                teacher_id="t1",
                first_name="Updated",
                salary=Decimal("95000.00"),
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.first_name == "Updated"
        assert dto.salary == Decimal("95000.00")
        assert uow.commits == 1

    def test_missing_teacher_returns_not_found(self) -> None:
        repo = _FakeTeacherRepository()
        _uow, _d, _r, handler = _make(repo, _Sink())

        result = handler.handle(
            UpdateTeacherCommand(tenant_id="school-1", teacher_id="nope")
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"  # type: ignore[union-attr]

    def test_cross_tenant_update_returns_not_found(self) -> None:
        """Cross-tenant -> NOT_FOUND at the handler (the API ownership
        probe already returned 403; no disclosure either way)."""
        repo = _FakeTeacherRepository()
        _uow, _d, _r, handler = _make(repo, _Sink())
        _create_teacher(repo)

        result = handler.handle(
            UpdateTeacherCommand(tenant_id="school-2", teacher_id="t1")
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"  # type: ignore[union-attr]

    def test_inactive_to_inactive_rejected(self) -> None:
        """RT-8: no status machine — re-affirming the soft-terminal
        state is a 400, not a no-op."""
        repo = _FakeTeacherRepository()
        sink = _Sink()
        uow, deactivate, _r, handler = _make(
            repo, sink, {"t001@example.com": _FakePrincipal("u-1", "ACTIVE")}
        )
        _create_teacher(repo)
        handler.handle(
            UpdateTeacherCommand(
                tenant_id="school-1", teacher_id="t1", is_active=False
            )
        )

        result = handler.handle(
            UpdateTeacherCommand(
                tenant_id="school-1", teacher_id="t1", is_active=False
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"  # type: ignore[union-attr]
        # Only the FIRST deactivation reached the identity coordination;
        # the re-affirmation was rejected before any second disable.
        assert len(deactivate.calls) == 1

    def test_deactivation_coordinates_identity_suspension(self) -> None:
        """RT-2: PUT is_active=false drives the Identity suspension via
        the EXISTING DeactivateUserCommand machinery."""
        repo = _FakeTeacherRepository()
        sink = _Sink()
        uow, deactivate, _r, handler = _make(
            repo, sink, {"t001@example.com": _FakePrincipal("u-1", "ACTIVE")}
        )
        _create_teacher(repo)

        result = handler.handle(
            UpdateTeacherCommand(
                tenant_id="school-1", teacher_id="t1", is_active=False
            )
        )
        assert result.is_success
        assert len(deactivate.calls) == 1
        assert deactivate.calls[0].user_id == "u-1"
        assert deactivate.calls[0].reason == "Teacher deactivated (RT-1)"
        assert uow.commits == 1
        events = [e for e in sink.events if e.aggregate_type == "Teacher"]  # type: ignore[attr-defined]
        assert any(type(e).__name__ == "TeacherDeactivated" for e in events)
    def test_deactivation_skips_already_suspended_principal(self) -> None:
        """Idempotent coordination: a retry after a mid-request failure
        must not re-disable (the disable is only legal ACTIVE -> SUSPENDED)."""
        repo = _FakeTeacherRepository()
        sink = _Sink()
        uow, deactivate, _r, handler = _make(
            repo, sink, {"t001@example.com": _FakePrincipal("u-1", "SUSPENDED")}
        )
        _create_teacher(repo)

        result = handler.handle(
            UpdateTeacherCommand(
                tenant_id="school-1", teacher_id="t1", is_active=False
            )
        )
        assert result.is_success
        assert deactivate.calls == []

    def test_deactivation_propagates_identity_failure(self) -> None:
        """A failed Identity suspension aborts the operation BEFORE the
        business boolean flips (fail-closed: never active-with-business-
        gone — the R-01 direction)."""
        from app.domains.shared.result import Failure

        repo = _FakeTeacherRepository()
        sink = _Sink()
        uow, deactivate, _r, handler = _make(
            repo, sink, {"t001@example.com": _FakePrincipal("u-1", "ACTIVE")}
        )
        deactivate.failure = Failure(code="VALIDATION", message="cannot disable")
        _create_teacher(repo)

        result = handler.handle(
            UpdateTeacherCommand(
                tenant_id="school-1", teacher_id="t1", is_active=False
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"  # type: ignore[union-attr]
        assert repo.get_by_id(TeacherId("t1")).is_active is True  # type: ignore[union-attr]

    def test_missing_identity_principal_is_conflict(self) -> None:
        repo = _FakeTeacherRepository()
        sink = _Sink()
        uow, _d, _r, handler = _make(repo, sink, {})  # no principal
        _create_teacher(repo)

        result = handler.handle(
            UpdateTeacherCommand(
                tenant_id="school-1", teacher_id="t1", is_active=False
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"  # type: ignore[union-attr]

    def test_reactivation_restores_identity(self) -> None:
        """RT-5: PUT is_active=true drives ``User.reactivate()``
        (SUSPENDED -> ACTIVE + credentials restored) — same record, no
        re-provisioning."""
        repo = _FakeTeacherRepository()
        sink = _Sink()
        uow, _d, reactivate, handler = _make(
            repo, sink, {"t001@example.com": _FakePrincipal("u-1", "SUSPENDED")}
        )
        _create_teacher(repo)
        handler.handle(
            UpdateTeacherCommand(
                tenant_id="school-1", teacher_id="t1", is_active=False
            )
        )

        result = handler.handle(
            UpdateTeacherCommand(
                tenant_id="school-1", teacher_id="t1", is_active=True
            )
        )
        assert result.is_success
        assert len(reactivate.calls) == 1
        assert reactivate.calls[0].user_id == "u-1"
        dto = result.unwrap()
        assert dto.is_active is True
        assert uow.commits == 2
        events = [e for e in sink.events if e.aggregate_type == "Teacher"]  # type: ignore[attr-defined]
        assert any(type(e).__name__ == "TeacherReactivated" for e in events)

    def test_reactivation_skips_already_active_principal(self) -> None:
        """``active -> active`` is a no-op edge (classes precedent) and
        the identity coordination is idempotent."""
        repo = _FakeTeacherRepository()
        sink = _Sink()
        uow, _d, reactivate, handler = _make(
            repo, sink, {"t001@example.com": _FakePrincipal("u-1", "ACTIVE")}
        )
        _create_teacher(repo)

        result = handler.handle(
            UpdateTeacherCommand(
                tenant_id="school-1", teacher_id="t1", is_active=True
            )
        )
        assert result.is_success
        assert reactivate.calls == []

    def test_reactivation_failure_leaves_teacher_inactive(self) -> None:
        """Fail-closed: a failed reactivation aborts BEFORE the identity
        change — the principal stays SUSPENDED and auth stays blocked."""
        from app.domains.shared.result import Failure

        repo = _FakeTeacherRepository()
        sink = _Sink()
        uow, _d, reactivate, handler = _make(
            repo, sink, {"t001@example.com": _FakePrincipal("u-1", "SUSPENDED")}
        )
        reactivate.failure = Failure(code="VALIDATION", message="cannot reactivate")
        _create_teacher(repo)
        handler.handle(
            UpdateTeacherCommand(
                tenant_id="school-1", teacher_id="t1", is_active=False
            )
        )

        result = handler.handle(
            UpdateTeacherCommand(
                tenant_id="school-1", teacher_id="t1", is_active=True
            )
        )
        assert result.is_failure
        assert repo.get_by_id(TeacherId("t1")).is_active is False  # type: ignore[union-attr]


class TestQueries:
    def test_get_teacher_tenant_scoped(self) -> None:
        repo = _FakeTeacherRepository()
        _create_teacher(repo, tenant_id="school-1")
        _create_teacher(
            repo,
            tenant_id="school-2",
            employee_code="T-002",
            email="t002@example.com",
            teacher_id="t2",
        )
        handler = GetTeacherByIdHandler(repo)

        result = handler.handle(
            GetTeacherByIdQuery(tenant_id="school-1", teacher_id="t1")
        )
        assert result.is_success
        assert result.unwrap().employee_code == "T-001"

        cross = handler.handle(
            GetTeacherByIdQuery(tenant_id="school-2", teacher_id="t1")
        )
        assert cross.is_failure
        assert cross.error_or_none().code == "NOT_FOUND"  # type: ignore[union-attr]

    def test_list_teachers_paged_with_search(self) -> None:
        repo = _FakeTeacherRepository()
        for i in range(5):
            _create_teacher(
                repo,
                employee_code=f"T-{i:03d}",
                email=f"t{i}@example.com",
                teacher_id=f"t{i}",
            )
        handler = ListTeachersHandler(repo)

        result = handler.handle(
            ListTeachersQuery(tenant_id="school-1", page=1, page_size=2)
        )
        assert result.is_success
        dtos, total = result.unwrap()
        assert total == 5
        assert len(dtos) == 2
        assert [d.employee_code for d in dtos] == ["T-000", "T-001"]

        searched = handler.handle(
            ListTeachersQuery(
                tenant_id="school-1", page=1, page_size=20, search="T-00"
            )
        )
        dtos2, total2 = searched.unwrap()
        assert total2 == 5

        page2 = handler.handle(
            ListTeachersQuery(tenant_id="school-1", page=3, page_size=2)
        )
        dtos3, _total3 = page2.unwrap()
        assert [d.employee_code for d in dtos3] == ["T-004"]
