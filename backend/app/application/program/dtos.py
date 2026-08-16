from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ProgramDTO:
    id: str
    tenant_id: str
    code: str
    name: str
    description: str | None
    display_order: int
    is_active: bool
    version: int
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None


@dataclass(frozen=True)
class CurriculumDTO:
    id: str
    tenant_id: str
    program_id: str
    code: str
    name: str
    description: str | None
    display_order: int
    is_active: bool
    version: int
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None


@dataclass(frozen=True)
class LevelDTO:
    id: str
    tenant_id: str
    curriculum_id: str
    code: str
    name: str
    description: str | None
    display_order: int
    is_active: bool
    version: int
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None


@dataclass(frozen=True)
class ScopeDTO:
    id: str
    tenant_id: str
    level_id: str
    code: str
    name: str
    description: str | None
    display_order: int
    is_active: bool
    version: int
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None
