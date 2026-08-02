from __future__ import annotations

from decimal import Decimal

from app.application.command import Command


class CreateProgramCommand(Command):
    def __init__(self, code: str, name: str, program_id: str | None = None) -> None:
        super().__init__()
        self.code = code
        self.name = name
        self.program_id = program_id


class ActivateProgramCommand(Command):
    def __init__(self, program_id: str) -> None:
        super().__init__()
        self.program_id = program_id


class ArchiveProgramCommand(Command):
    def __init__(self, program_id: str) -> None:
        super().__init__()
        self.program_id = program_id


class RestoreProgramCommand(Command):
    def __init__(self, program_id: str) -> None:
        super().__init__()
        self.program_id = program_id


class AddLevelCommand(Command):
    def __init__(
        self,
        program_id: str,
        sequence_number: int,
        code: str | None = None,
        name: str = "",
    ) -> None:
        super().__init__()
        self.program_id = program_id
        self.sequence_number = sequence_number
        self.code = code
        self.name = name


class RemoveLevelCommand(Command):
    def __init__(self, program_id: str, level_id: str) -> None:
        super().__init__()
        self.program_id = program_id
        self.level_id = level_id


class AssignBookPackageCommand(Command):
    def __init__(
        self,
        program_id: str,
        level_id: str,
        name: str,
        description: str = "",
        price_amount: Decimal | None = None,
    ) -> None:
        super().__init__()
        self.program_id = program_id
        self.level_id = level_id
        self.name = name
        self.description = description
        self.price_amount = price_amount


class AssignAssessmentPlanCommand(Command):
    def __init__(
        self,
        program_id: str,
        level_id: str,
        name: str,
        description: str = "",
    ) -> None:
        super().__init__()
        self.program_id = program_id
        self.level_id = level_id
        self.name = name
        self.description = description
