from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.program.commands import (
    ActivateProgramCommand,
    AddLevelCommand,
    ArchiveProgramCommand,
    AssignAssessmentPlanCommand,
    AssignBookPackageCommand,
    CreateProgramCommand,
    RemoveLevelCommand,
    RestoreProgramCommand,
)
from app.application.program.dtos import LevelDTO, ProgramDTO
from app.application.program.queries import (
    GetProgramByIdQuery,
    GetProgramLevelsQuery,
    ListActiveProgramsQuery,
    ListProgramsQuery,
)
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.academic.entities.assessment_plan import AssessmentPlan
from app.domains.academic.entities.book_package import BookPackage
from app.domains.academic.entities.level import Level
from app.domains.academic.entities.program import Program
from app.domains.academic.exceptions import InvalidLevelSequenceError
from app.domains.academic.repositories import ProgramRepository
from app.domains.academic.value_objects.book_price import BookPrice
from app.domains.academic.value_objects.level_code import LevelCode
from app.domains.academic.value_objects.program_code import ProgramCode
from app.domains.shared.result import Failure, Result


def _program_to_dto(program: Program) -> ProgramDTO:
    code_str = str(program.code) if program.code else ""
    levels = [
        LevelDTO(
            id=str(level.id),
            program_id=level.program_id,
            sequence_number=level.sequence_number,
            code=str(level.code) if level.code else None,
            name=level.name,
            book_package_name=level.book_package.name if level.book_package else None,
            assessment_plan_name=level.assessment_plan.name if level.assessment_plan else None,
        )
        for level in program.levels
    ]
    return ProgramDTO(
        id=program.id,
        code=code_str,
        name=program.name,
        status=program.status,
        levels=levels,
    )


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, InvalidLevelSequenceError):
        return Failure(code="INVALID_STATE", message=str(e))
    return Failure(code="DOMAIN_ERROR", message=str(e))


# ---------------------------------------------------------------------------
# Command Handlers
# ---------------------------------------------------------------------------


class CreateProgramHandler(CommandHandler[CreateProgramCommand, Result[ProgramDTO, Failure]]):
    def __init__(
        self,
        repository: ProgramRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(self, command: CreateProgramCommand) -> Result[ProgramDTO, Failure]:
        try:
            code = ProgramCode(value=command.code)
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))

        if self._repository.exists_by_code(code):
            return Result.failure(
                Failure(code="VALIDATION", message=f"Program code '{command.code}' already exists")
            )

        try:
            program = Program.create(
                code=code,
                name=command.name,
                program_id=command.program_id,
            )
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))

        self._repository.add(program)
        self._uow.commit()
        self._event_publisher.publish_many(program.pull_events())
        return Result.success(_program_to_dto(program))


class ActivateProgramHandler(CommandHandler[ActivateProgramCommand, Result[ProgramDTO, Failure]]):
    def __init__(
        self,
        repository: ProgramRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(self, command: ActivateProgramCommand) -> Result[ProgramDTO, Failure]:
        program = self._repository.get_by_id(command.program_id)
        if program is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Program {command.program_id} not found")
            )

        try:
            program.activate()
        except InvalidLevelSequenceError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(program)
        self._uow.commit()
        self._event_publisher.publish_many(program.pull_events())
        return Result.success(_program_to_dto(program))


class ArchiveProgramHandler(CommandHandler[ArchiveProgramCommand, Result[ProgramDTO, Failure]]):
    def __init__(
        self,
        repository: ProgramRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(self, command: ArchiveProgramCommand) -> Result[ProgramDTO, Failure]:
        program = self._repository.get_by_id(command.program_id)
        if program is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Program {command.program_id} not found")
            )

        try:
            program.archive()
        except InvalidLevelSequenceError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(program)
        self._uow.commit()
        self._event_publisher.publish_many(program.pull_events())
        return Result.success(_program_to_dto(program))


class RestoreProgramHandler(CommandHandler[RestoreProgramCommand, Result[ProgramDTO, Failure]]):
    def __init__(
        self,
        repository: ProgramRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(self, command: RestoreProgramCommand) -> Result[ProgramDTO, Failure]:
        program = self._repository.get_by_id(command.program_id)
        if program is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Program {command.program_id} not found")
            )

        try:
            program.restore()
        except InvalidLevelSequenceError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(program)
        self._uow.commit()
        self._event_publisher.publish_many(program.pull_events())
        return Result.success(_program_to_dto(program))


class AddLevelHandler(CommandHandler[AddLevelCommand, Result[ProgramDTO, Failure]]):
    def __init__(
        self,
        repository: ProgramRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(self, command: AddLevelCommand) -> Result[ProgramDTO, Failure]:
        program = self._repository.get_by_id(command.program_id)
        if program is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Program {command.program_id} not found")
            )

        try:
            level_code = LevelCode(value=command.code) if command.code else None
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))

        level = Level(
            id=UUID(self._repository.next_id()),
            sequence_number=command.sequence_number,
            code=level_code,
            name=command.name,
        )

        try:
            program.add_level(level)
        except InvalidLevelSequenceError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(program)
        self._uow.commit()
        self._event_publisher.publish_many(program.pull_events())
        return Result.success(_program_to_dto(program))


class RemoveLevelHandler(CommandHandler[RemoveLevelCommand, Result[ProgramDTO, Failure]]):
    def __init__(
        self,
        repository: ProgramRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(self, command: RemoveLevelCommand) -> Result[ProgramDTO, Failure]:
        program = self._repository.get_by_id(command.program_id)
        if program is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Program {command.program_id} not found")
            )

        try:
            program.remove_level(command.level_id)
        except InvalidLevelSequenceError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(program)
        self._uow.commit()
        self._event_publisher.publish_many(program.pull_events())
        return Result.success(_program_to_dto(program))


class AssignBookPackageHandler(
    CommandHandler[AssignBookPackageCommand, Result[ProgramDTO, Failure]]
):
    def __init__(
        self,
        repository: ProgramRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(self, command: AssignBookPackageCommand) -> Result[ProgramDTO, Failure]:
        program = self._repository.get_by_id(command.program_id)
        if program is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Program {command.program_id} not found")
            )

        price: BookPrice | None = None
        if command.price_amount is not None:
            try:
                price = BookPrice(amount=Decimal(str(command.price_amount)))
            except ValueError as e:
                return Result.failure(Failure(code="VALIDATION", message=str(e)))

        package = BookPackage(
            id=UUID(self._repository.next_id()),
            name=command.name,
            description=command.description,
            price=price,
        )

        try:
            program.assign_book_package_to_level(command.level_id, package)
        except InvalidLevelSequenceError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(program)
        self._uow.commit()
        self._event_publisher.publish_many(program.pull_events())
        return Result.success(_program_to_dto(program))


class AssignAssessmentPlanHandler(
    CommandHandler[AssignAssessmentPlanCommand, Result[ProgramDTO, Failure]]
):
    def __init__(
        self,
        repository: ProgramRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(self, command: AssignAssessmentPlanCommand) -> Result[ProgramDTO, Failure]:
        program = self._repository.get_by_id(command.program_id)
        if program is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Program {command.program_id} not found")
            )

        plan = AssessmentPlan(
            id=UUID(self._repository.next_id()),
            name=command.name,
            description=command.description,
        )

        try:
            program.assign_assessment_plan_to_level(command.level_id, plan)
        except InvalidLevelSequenceError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(program)
        self._uow.commit()
        self._event_publisher.publish_many(program.pull_events())
        return Result.success(_program_to_dto(program))


# ---------------------------------------------------------------------------
# Query Handlers
# ---------------------------------------------------------------------------


class GetProgramByIdHandler(
    QueryHandler[GetProgramByIdQuery, Result[ProgramDTO, Failure]]
):
    def __init__(self, repository: ProgramRepository) -> None:
        self._repository = repository

    def handle(self, query: GetProgramByIdQuery) -> Result[ProgramDTO, Failure]:
        program = self._repository.get_by_id(query.program_id)
        if program is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Program {query.program_id} not found")
            )
        return Result.success(_program_to_dto(program))


class ListProgramsHandler(QueryHandler[ListProgramsQuery, Result[list[ProgramDTO], Failure]]):
    def __init__(self, repository: ProgramRepository) -> None:
        self._repository = repository

    def handle(self, query: ListProgramsQuery) -> Result[list[ProgramDTO], Failure]:
        programs = self._repository.list_all()
        return Result.success([_program_to_dto(p) for p in programs])


class ListActiveProgramsHandler(
    QueryHandler[ListActiveProgramsQuery, Result[list[ProgramDTO], Failure]]
):
    def __init__(self, repository: ProgramRepository) -> None:
        self._repository = repository

    def handle(self, query: ListActiveProgramsQuery) -> Result[list[ProgramDTO], Failure]:
        programs = self._repository.get_active()
        return Result.success([_program_to_dto(p) for p in programs])


class GetProgramLevelsHandler(
    QueryHandler[GetProgramLevelsQuery, Result[list[LevelDTO], Failure]]
):
    def __init__(self, repository: ProgramRepository) -> None:
        self._repository = repository

    def handle(self, query: GetProgramLevelsQuery) -> Result[list[LevelDTO], Failure]:
        program = self._repository.get_by_id(query.program_id)
        if program is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Program {query.program_id} not found")
            )
        levels = [
            LevelDTO(
                id=str(level.id),
                program_id=level.program_id,
                sequence_number=level.sequence_number,
                code=str(level.code) if level.code else None,
                name=level.name,
                book_package_name=level.book_package.name if level.book_package else None,
                assessment_plan_name=level.assessment_plan.name if level.assessment_plan else None,
            )
            for level in program.levels
        ]
        return Result.success(levels)
