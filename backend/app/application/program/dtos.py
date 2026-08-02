from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class LevelDTO:
    id: str
    program_id: str
    sequence_number: int
    code: str | None
    name: str
    book_package_name: str | None
    assessment_plan_name: str | None


@dataclass(frozen=True)
class ProgramDTO:
    id: str
    code: str
    name: str
    status: str
    levels: list[LevelDTO] = field(default_factory=list)


def _build_level_dto(
    level_id: str,
    program_id: str,
    sequence_number: int,
    code: str | None,
    name: str,
    book_package_name: str | None = None,
    assessment_plan_name: str | None = None,
) -> LevelDTO:
    return LevelDTO(
        id=level_id,
        program_id=program_id,
        sequence_number=sequence_number,
        code=code,
        name=name,
        book_package_name=book_package_name,
        assessment_plan_name=assessment_plan_name,
    )
