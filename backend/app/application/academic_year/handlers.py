from __future__ import annotations

from datetime import date

from app.application.academic_year.commands import (
    CreateAcademicYearCommand,
    UpdateAcademicYearCommand,
)
from app.application.academic_year.dtos import AcademicYearDTO
from app.application.academic_year.queries import (
    GetAcademicYearByIdQuery,
    ListAcademicYearsQuery,
)
from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.academic_year.entities.academic_year import (
    AcademicYear,
    AcademicYearStatus,
)
from app.domains.academic_year.identifiers import AcademicYearId
from app.domains.academic_year.repositories import AcademicYearRepository
from app.domains.shared.result import Failure, Result


def _not_found(entity: str, entity_id: object) -> Failure:
    return Failure(code="NOT_FOUND", message=f"{entity} {entity_id} not found")


def _conflict(message: str) -> Failure:
    return Failure(code="CONFLICT", message=message)


def _validation(message: str) -> Failure:
    return Failure(code="VALIDATION", message=message)


def _academic_year_dto(year: AcademicYear) -> AcademicYearDTO:
    return AcademicYearDTO(
        id=str(year.id),
        tenant_id=year.tenant_id,
        name=year.name,
        start_date=year.start_date,
        end_date=year.end_date,
        status=year.status.name,
        is_current=year.is_current,
        created_at=year.created_at,
        updated_at=year.updated_at,
        version=year.version,
    )


def _validate_dates(
    start_date: date, end_date: date
) -> Failure | None:
    if start_date >= end_date:
        return _validation(
            "Start date must be before end date"
        )
    return None


class CreateAcademicYearHandler(
    CommandHandler[CreateAcademicYearCommand, Result[AcademicYearDTO, Failure]]
):
    """Ratified command (ADR-038 §5) — creates the AcademicYear with the
    ratified single rule (ADR-038 R-7): ``is_current=True`` -> the year
    lands ACTIVE, and the PREVIOUS current year (if any) is auto-closed
    (``is_current=False`` + ``status=CLOSED``) inside the same
    transaction — legacy service parity (the legacy service demoted the
    previous current with the same semantics). ``name`` uniqueness ->
    CONFLICT 409 (R-2; dual-enforced by the live PG unique
    ``uq_school_academic_year``) and date-range overlap -> CONFLICT 409;
    invalid dates -> VALIDATION 400. Publishes AcademicYearCreated (and
    the demoted sibling's AcademicYearClosed) post-commit (ADR-038 §7)."""

    def __init__(
        self,
        repository: AcademicYearRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CreateAcademicYearCommand
    ) -> Result[AcademicYearDTO, Failure]:
        date_error = _validate_dates(
            command.start_date, command.end_date
        )
        if date_error is not None:
            return Result.failure(date_error)
        if self._repository.find_by_name(
            command.tenant_id, command.name
        ) is not None:
            return Result.failure(
                _conflict(
                    f"Academic year name already exists: {command.name}"
                )
            )
        if self._repository.find_overlapping(
            command.tenant_id, command.start_date, command.end_date
        ) is not None:
            return Result.failure(
                _conflict(
                    "Academic year overlaps an existing academic year "
                    "in this school"
                )
            )
        year = AcademicYear.create(
            tenant_id=command.tenant_id,
            name=command.name,
            start_date=command.start_date,
            end_date=command.end_date,
            is_current=command.is_current,
        )
        demoted: AcademicYear | None = None
        if command.is_current:
            current = self._repository.get_current(command.tenant_id)
            if current is not None and str(current.id) != str(year.id):
                current.demote_from_current()
                self._repository.update(current)
                demoted = current
        self._repository.add(year)
        self._uow.commit()
        events = list(year.pull_events())
        if demoted is not None:
            events.extend(demoted.pull_events())
        self._event_publisher.publish_many(events)
        return Result.success(_academic_year_dto(year))


class UpdateAcademicYearHandler(
    CommandHandler[UpdateAcademicYearCommand, Result[AcademicYearDTO, Failure]]
):
    """Ratified command (ADR-038 §5) — field edits + the status
    lifecycle edge via PUT /academic-years/{id}:

    * ``name`` uniqueness probe (409 — cross-year only, R-2)
    * date-range overlap probe excluding self (409)
    * invalid dates -> 400
    * close-guard (ADR-038 R-3): ACTIVE -> soft-terminal (CLOSED/ARCHIVED)
      is rejected (409) while the year has live references (raw COUNT
      probe over any tenant-scoped Class row)
    * reactivate (soft-terminal -> ACTIVE) is unrestrained (ADR-038 §5)
    * transitions between non-ACTIVE states are rejected (400 — the
      lifecycle is ACTIVE <-> INACTIVE ONLY, no status machine)
    * current-switch (ADR-038 R-7): ``is_current=True`` makes this year
      current (ACTIVE) and auto-closes the previous current year inside
      the same transaction
    * publishes AcademicYearUpdated / AcademicYearClosed /
      AcademicYearReactivated post-commit (ADR-038 §7).
    """

    def __init__(
        self,
        repository: AcademicYearRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: UpdateAcademicYearCommand
    ) -> Result[AcademicYearDTO, Failure]:
        year = self._repository.get_by_id(
            AcademicYearId(command.academic_year_id)
        )
        if year is None or year.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("AcademicYear", command.academic_year_id)
            )
        start_date = command.start_date or year.start_date
        end_date = command.end_date or year.end_date
        date_error = _validate_dates(start_date, end_date)
        if date_error is not None:
            return Result.failure(date_error)
        if (
            command.name is not None
            and command.name != year.name
            and self._repository.find_by_name(
                command.tenant_id, command.name
            )
            is not None
        ):
            return Result.failure(
                _conflict(
                    f"Academic year name already exists: {command.name}"
                )
            )
        overlap = self._repository.find_overlapping(
            command.tenant_id,
            start_date,
            end_date,
            exclude_id=year.id,
        )
        if overlap is not None:
            return Result.failure(
                _conflict(
                    "Academic year overlaps an existing academic year "
                    "for the school"
                )
            )
        # Status lifecycle edge (ADR-038 §5) — ACTIVE <-> INACTIVE ONLY.
        target_status = (
            AcademicYearStatus.from_pg(command.status)
            if command.status is not None
            else None
        )
        if (
            target_status is not None
            and target_status is not year.status
        ):
            if year.status is AcademicYearStatus.ACTIVE:
                # ACTIVE -> soft-terminal: the close-guard.
                references = self._repository.count_references(
                    command.tenant_id, command.academic_year_id
                )
                if references:
                    return Result.failure(
                        _conflict(
                            f"Academic year {command.academic_year_id} is "
                            f"referenced by {references} class(es) and "
                            "cannot be closed"
                        )
                    )
            elif target_status is not AcademicYearStatus.ACTIVE:
                # soft-terminal -> different soft-terminal: rejected —
                # no status machine (ADR-038 §5).
                return Result.failure(
                    _validation(
                        "Transition between inactive states is not "
                        "supported: "
                        f"{year.status.name} -> {target_status.name}"
                    )
                )

        demoted: AcademicYear | None = None
        if (command.name, command.start_date, command.end_date) != (
            None, None, None,
        ):
            year.update(
                name=command.name,
                start_date=command.start_date,
                end_date=command.end_date,
            )
        if (
            target_status is not None
            and target_status is not year.status
        ):
            if year.status is AcademicYearStatus.ACTIVE:
                year.close(target_status)
            elif target_status is AcademicYearStatus.ACTIVE:
                year.reactivate()
        if command.is_current is not None:
            if command.is_current:
                current = self._repository.get_current(command.tenant_id)
                if (
                    current is not None
                    and str(current.id) != str(year.id)
                ):
                    current.demote_from_current()
                    self._repository.update(current)
                    demoted = current
                year.set_current()
            else:
                # Explicit un-set — R-7 rule parity: clearing the flag
                # does NOT close the year (legacy service parity — the
                # legacy update merely cleared ``is_current``; the close
                # only happens through the explicit status edge (guarded)
                # or the ratified switch rule (demote)).
                if year.is_current:
                    year.clear_current()
        self._repository.update(year)
        self._uow.commit()
        events = list(year.pull_events())
        if demoted is not None:
            events.extend(demoted.pull_events())
        self._event_publisher.publish_many(events)
        return Result.success(_academic_year_dto(year))


class GetAcademicYearByIdHandler(
    QueryHandler[GetAcademicYearByIdQuery, Result[AcademicYearDTO, Failure]]
):
    def __init__(self, repository: AcademicYearRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetAcademicYearByIdQuery
    ) -> Result[AcademicYearDTO, Failure]:
        year = self._repository.get_by_id(
            AcademicYearId(query.academic_year_id)
        )
        if year is None or year.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("AcademicYear", query.academic_year_id)
            )
        return Result.success(_academic_year_dto(year))


class ListAcademicYearsHandler(
    QueryHandler[ListAcademicYearsQuery, Result[list[AcademicYearDTO], Failure]]
):
    def __init__(self, repository: AcademicYearRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAcademicYearsQuery
    ) -> Result[list[AcademicYearDTO], Failure]:
        years = self._repository.list_by_tenant(query.tenant_id)
        return Result.success([_academic_year_dto(y) for y in years])