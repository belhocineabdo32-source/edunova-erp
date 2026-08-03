from dataclasses import dataclass

from app.application.query import Query
from app.domains.program.identifiers import LevelId
from app.domains.shared.identifier import ProgramId


@dataclass(frozen=True)
class GetProgramByIdQuery(Query):
    program_id: ProgramId


@dataclass(frozen=True)
class ListProgramsQuery(Query):
    pass


@dataclass(frozen=True)
class GetLevelByIdQuery(Query):
    level_id: LevelId


@dataclass(frozen=True)
class ListLevelsQuery(Query):
    pass