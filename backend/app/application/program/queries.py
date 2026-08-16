from dataclasses import dataclass

from app.application.query import Query
from app.domains.program.identifiers import CurriculumId, LevelId, ScopeId
from app.domains.shared.identifier import ProgramId


@dataclass(frozen=True)
class GetProgramByIdQuery(Query):
    program_id: ProgramId


@dataclass(frozen=True)
class ListProgramsQuery(Query):
    pass


@dataclass(frozen=True)
class GetCurriculumByIdQuery(Query):
    curriculum_id: CurriculumId


@dataclass(frozen=True)
class ListCurriculaQuery(Query):
    program_id: str | None = None


@dataclass(frozen=True)
class GetLevelByIdQuery(Query):
    level_id: LevelId


@dataclass(frozen=True)
class ListLevelsQuery(Query):
    curriculum_id: str | None = None


@dataclass(frozen=True)
class GetScopeByIdQuery(Query):
    scope_id: ScopeId


@dataclass(frozen=True)
class ListScopesQuery(Query):
    level_id: str | None = None
