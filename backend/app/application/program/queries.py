from __future__ import annotations

from app.application.query import Query


class GetProgramByIdQuery(Query):
    def __init__(self, program_id: str) -> None:
        self.program_id = program_id


class ListProgramsQuery(Query):
    pass


class ListActiveProgramsQuery(Query):
    pass


class GetProgramLevelsQuery(Query):
    def __init__(self, program_id: str) -> None:
        self.program_id = program_id
