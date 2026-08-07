"""BCMP-011 (Academic Years BC) — application-layer tests (ADR-038 §5/§6).

Covers: the ratified command surface (CreateAcademicYear /
UpdateAcademicYear), the name-uniqueness invariant (409 — R-2 dual
enforcement), the date-overlap invariant (409 — app-level guarantee),
invalid-date rejection (400), the close-guard (ADR-038 R-3 — any live
Class reference -> 409; delete is replaced by guarded close, ADR-038
R-1), the reactivation edge (no guard), the inactive->inactive
transition rejection (400 — no status machine, ADR-038 §5), the
dual-flag single rule (R-7 — current switch auto-closes the previous
current in one transaction; explicit is_current=False clears the flag
only), post-commit event publication (Created/Updated/Closed/
Reactivated), tenant parity guards (cross-tenant reads/writes -> 404),
and the ratified queries.
"""

from __future__ import annotations

from datetime import date

import pytest

from app.application.academic_year.commands import (
    CreateAcademicYearCommand,
    UpdateAcademicYearCommand,
)
from app.application.academic_year.handlers import (
    CreateAcademicYearHandler,
    GetAcademicYearByIdHandler,
    ListAcademicYearsHandler,
    UpdateAcademicYearHandler,
)
from app.application.academic_year.queries import (
    GetAcademicYearByIdQuery,
    ListAcademicYearsQuery,
)
from app.application.event_publisher import EventPublisher
from app.domains.academic_year.entities.academic_year import (
    AcademicYear,
    AcademicYearStatus,
)
from app.domains.academic_year.events.academic_year_closed import (
    AcademicYearClosed,
)
from app.domains.academic_year.events.academic_year_created import (
    AcademicYearCreated,
)
from app.domains.academic_year.events.academic_year_reactivated import (
    AcademicYearReactivated,
)
from app.domains.academic_year.events.academic_year_updated import (
    AcademicYearUpdated,
)
from app.domains.academic_year.identifiers import AcademicYearId
from app.domains.academic_year.repositories import AcademicYearRepository

TENANT_A = "school-a"
TENANT_B = "school-b"

D = date


class _FakeAcademicYearRepo(AcademicYearRepository):
    """In-memory AcademicYearRepository (application-test scope) —
    mirrors the certified SqlAlchemy semantics: tenant-scoped reads,
    name uniqueness, overlap probe, current-year probe, and the
    reference-count probe."""

    def __init__(self) -> None:
        self._rows: dict[str, AcademicYear] = {}
        self._references: dict[str, int] = {}
        self._scope: str | None = None

    def scoped(self, tenant_id: str) -> "_FakeAcademicYearRepo":
        clone = _FakeAcademicYearRepo()
        clone._rows = self._rows
        clone._references = self._references
        clone._scope = tenant_id
        return clone

    def get_by_id(self, id: AcademicYearId):
        row = self._rows.get(str(id))
        if row is not None and row.tenant_id != self._scope:
            return None
        return row

    def exists_by_id(self, id: AcademicYearId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str):
        return [y for y in self._rows.values() if y.tenant_id == tenant_id]

    def get_current(self, tenant_id: str):
        for y in self._rows.values():
            if y.tenant_id == tenant_id and y.is_current:
                return y
        return None

    def find_by_name(self, tenant_id: str, name: str):
        for y in self._rows.values():
            if y.tenant_id == tenant_id and y.name == name:
                return y
        return None

    def find_overlapping(
        self,
        tenant_id: str,
        start_date: date,
        end_date: date,
        exclude_id: AcademicYearId | None = None,
    ):
        for y in self._rows.values():
            if y.tenant_id != tenant_id:
                continue
            if exclude_id is not None and str(y.id) == str(exclude_id):
                continue
            if y.start_date <= end_date and y.end_date >= start_date:
                return y
        return None

    def count_references(self, tenant_id: str, academic_year_id: str) -> int:
        return self._references.get(academic_year_id, 0)

    def add(self, year: AcademicYear) -> None:
        if self._scope is None:
            raise ValueError("add() requires a tenant_id")
        self._rows[str(year.id)] = year

    def update(self, year: AcademicYear) -> None:
        if self._scope is None:
            raise ValueError("update() requires a tenant_id")
        self._rows[str(year.id)] = year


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

    def subscribe(self, handler) -> None:  # pragma: no cover
        pass


def _repo(tenant: str = TENANT_A) -> _FakeAcademicYearRepo:
    return _FakeAcademicYearRepo().scoped(tenant)


def _create_handler(repo, uow, publisher):
    return CreateAcademicYearHandler(repo, uow, publisher)


def _update_handler(repo, uow, publisher):
    return UpdateAcademicYearHandler(repo, uow, publisher)


def _seed_year(repo: _FakeAcademicYearRepo, **kw) -> AcademicYear:
    year = AcademicYear.create(
        tenant_id=kw.pop("tenant_id", TENANT_A),
        name=kw.pop("name", "2025-2026"),
        start_date=kw.pop("start_date", D(2025, 9, 1)),
        end_date=kw.pop("end_date", D(2026, 6, 30)),
        **kw,
    )
    repo.add(year)
    year.pull_events()
    return year


def _create_command(**kw) -> CreateAcademicYearCommand:
    return CreateAcademicYearCommand(
        tenant_id=kw.pop("tenant_id", TENANT_A),
        name=kw.pop("name", "2026-2027"),
        start_date=kw.pop("start_date", D(2026, 9, 1)),
        end_date=kw.pop("end_date", D(2027, 6, 30)),
        **kw,
    )


class TestCreateAcademicYear:
    def test_create_planned_year(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        result = _create_handler(repo, uow, publisher).handle(
            _create_command()
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.tenant_id == TENANT_A
        assert dto.status == "PLANNED"
        assert dto.is_current is False
        assert uow.commits == 1
        assert len(publisher.published) == 1
        assert isinstance(publisher.published[0], AcademicYearCreated)
        assert publisher.published[0].tenant_id == TENANT_A

    def test_create_as_current_lands_active(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        result = _create_handler(repo, uow, publisher).handle(
            _create_command(is_current=True)
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "ACTIVE"
        assert dto.is_current is True

    def test_create_duplicate_name_conflict(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        _seed_year(repo, name="2026-2027")
        result = _create_handler(repo, uow, publisher).handle(
            _create_command(name="2026-2027")
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"
        assert result.error_or_none().message == (
            "Academic year name already exists: 2026-2027"
        )
        assert uow.commits == 0

    def test_create_same_name_other_tenant_ok(self) -> None:
        repo_a, repo_b = _repo(TENANT_A), _repo(TENANT_B)
        _seed_year(repo_a, name="2026-2027")
        result = _create_handler(repo_b, _FakeUoW(), _FakePublisher()).handle(
            _create_command(tenant_id=TENANT_B, name="2026-2027")
        )
        assert result.is_success

    def test_create_overlap_conflict(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        _seed_year(repo)  # 2025-09-01 .. 2026-06-30
        result = _create_handler(repo, uow, publisher).handle(
            _create_command(
                start_date=D(2026, 6, 1),
                end_date=D(2027, 6, 30),
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_create_invalid_dates_validation(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        result = _create_handler(repo, uow, publisher).handle(
            _create_command(
                start_date=D(2027, 9, 1),
                end_date=D(2026, 6, 30),
            )
        )
        assert result.is_failure
        err = result.error_or_none()
        assert err.code == "VALIDATION"
        assert uow.commits == 0

    def test_create_as_current_demotes_previous_current(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        old = _seed_year(repo, is_current=True)
        result = _create_handler(repo, uow, publisher).handle(
            _create_command(is_current=True)
        )
        assert result.is_success
        fresh = repo.get_by_id(AcademicYearId(result.unwrap().id))
        assert fresh.status is AcademicYearStatus.ACTIVE
        assert fresh.is_current is True
        demoted = repo.get_by_id(old.id)
        assert demoted.is_current is False
        assert demoted.status is AcademicYearStatus.CLOSED
        # Both the created + the demoted sibling publish post-commit.
        assert isinstance(publisher.published[0], AcademicYearCreated)
        assert isinstance(publisher.published[1], AcademicYearClosed)
        assert publisher.published[1].academic_year_id == str(old.id)


class TestUpdateAcademicYear:
    def test_field_edit(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        year = _seed_year(repo)
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
                name="2025-2026 v2",
            )
        )
        assert result.is_success
        assert result.unwrap().name == "2025-2026 v2"
        assert uow.commits == 1
        assert len(publisher.published) == 1
        assert isinstance(publisher.published[0], AcademicYearUpdated)

    def test_update_missing_year_not_found(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id="year-missing",
                name="X",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"
        assert uow.commits == 0

    def test_update_cross_tenant_not_found(self) -> None:
        repo_a = _repo(TENANT_A)
        year = _seed_year(repo_a)
        repo_b = _repo(TENANT_B)
        result = _update_handler(repo_b, _FakeUoW(), _FakePublisher()).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_B,
                academic_year_id=str(year.id),
                name="stolen",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_update_duplicate_name_conflict(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        _seed_year(repo, name="2024-2025")
        year = _seed_year(repo, name="2025-2026")
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
                name="2024-2025",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_update_keep_own_name_ok(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        year = _seed_year(repo, name="2025-2026")
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
                name="2025-2026",
                start_date=D(2025, 9, 2),
            )
        )
        assert result.is_success

    def test_update_overlap_excluding_self(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        year = _seed_year(repo)  # 2025-09-01 .. 2026-06-30
        # Same dates on itself: allowed (own row excluded).
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
                start_date=D(2025, 9, 1),
                end_date=D(2026, 6, 30),
            )
        )
        assert result.is_success
        # Overlap with ANOTHER year -> 409.
        _seed_year(repo, name="2024-2025", start_date=D(2024, 9, 1),
                   end_date=D(2025, 6, 30))
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
                start_date=D(2024, 10, 1),
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_update_invalid_dates_validation(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        year = _seed_year(repo)
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
                start_date=D(2027, 9, 1),
                end_date=D(2026, 6, 30),
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_close_active_year(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        year = _seed_year(repo, is_current=True)
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
                status="CLOSED",
            )
        )
        assert result.is_success
        assert result.unwrap().status == "CLOSED"
        events = publisher.published
        assert len(events) == 1
        assert isinstance(events[0], AcademicYearClosed)

    def test_close_guarded_when_referenced(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        year = _seed_year(repo, is_current=True)
        repo._references[str(year.id)] = 1
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
                status="CLOSED",
            )
        )
        assert result.is_failure
        err = result.error_or_none()
        assert err.code == "CONFLICT"
        assert "class" in err.message.lower()
        assert uow.commits == 0
        # Row stays ACTIVE.
        assert repo.get_by_id(year.id).status is AcademicYearStatus.ACTIVE

    def test_reactivate_unrestrained(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        year = _seed_year(repo, is_current=True)
        # Close cleanly (no references yet).
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
                status="CLOSED",
            )
        )
        assert result.is_success
        # References exist — the guard does NOT block reactivation.
        repo._references[str(year.id)] = 2
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
                status="ACTIVE",
            )
        )
        assert result.is_success
        assert result.unwrap().status == "ACTIVE"
        assert isinstance(publisher.published[-1], AcademicYearReactivated)

    def test_inactive_to_inactive_rejected(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        year = _seed_year(repo, is_current=True)
        repo._references[str(year.id)] = 0
        _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
                status="CLOSED",
            )
        )
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
                status="ARCHIVED",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_noop_update_emits_no_events(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        year = _seed_year(repo)
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
            )
        )
        assert result.is_success
        assert uow.commits == 1
        assert publisher.published == []

    def test_switch_current_demotes_previous(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        old = _seed_year(repo, name="2025-2026", is_current=True)
        new = _seed_year(
            repo, name="2024-2025",
            start_date=D(2024, 9, 1), end_date=D(2025, 6, 30),
        )
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(new.id),
                is_current=True,
            )
        )
        assert result.is_success
        assert result.unwrap().status == "ACTIVE"
        assert result.unwrap().is_current is True
        assert repo.get_by_id(old.id).status is AcademicYearStatus.CLOSED
        assert repo.get_by_id(old.id).is_current is False
        # Both aggregates publish post-commit.
        events = publisher.published
        assert isinstance(events[0], AcademicYearReactivated)  # new
        assert isinstance(events[1], AcademicYearClosed)  # old (demoted)

    def test_clear_current_flag_only(self) -> None:
        repo, uow, publisher = _repo(), _FakeUoW(), _FakePublisher()
        year = _seed_year(repo, is_current=True)
        result = _update_handler(repo, uow, publisher).handle(
            UpdateAcademicYearCommand(
                tenant_id=TENANT_A,
                academic_year_id=str(year.id),
                is_current=False,
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.is_current is False
        assert dto.status == "ACTIVE"  # flag cleared only — no auto-close
        assert isinstance(publisher.published[-1], AcademicYearUpdated)


class TestQueries:
    def test_list_tenant_scoped(self) -> None:
        repo_a = _repo(TENANT_A)
        _seed_year(repo_a, name="2025-2026")
        _seed_year(repo_a, name="2024-2025")
        repo_b = _repo(TENANT_B)
        _seed_year(repo_b, name="2030-2031")
        result = ListAcademicYearsHandler(repo_a).handle(
            ListAcademicYearsQuery(tenant_id=TENANT_A)
        )
        assert result.is_success
        names = [d.name for d in result.unwrap()]
        assert names == ["2025-2026", "2024-2025"]

    def test_get_happy(self) -> None:
        repo = _repo(TENANT_A)
        year = _seed_year(repo)
        result = GetAcademicYearByIdHandler(repo).handle(
            GetAcademicYearByIdQuery(tenant_id=TENANT_A,
                                     academic_year_id=str(year.id))
        )
        assert result.is_success
        assert result.unwrap().name == "2025-2026"

    def test_get_missing_not_found(self) -> None:
        repo = _repo(TENANT_A)
        result = GetAcademicYearByIdHandler(repo).handle(
            GetAcademicYearByIdQuery(tenant_id=TENANT_A,
                                     academic_year_id="year-missing")
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_get_cross_tenant_not_found(self) -> None:
        repo_a = _repo(TENANT_A)
        year = _seed_year(repo_a)
        repo_b = _repo(TENANT_B)
        result = GetAcademicYearByIdHandler(repo_b).handle(
            GetAcademicYearByIdQuery(tenant_id=TENANT_B,
                                     academic_year_id=str(year.id))
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"