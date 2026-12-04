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
    # ACT-23 (ADR-033 §20.6/§20.8): the one released Program column. Declared
    # after ``version`` purely for dataclass field ordering — every producer
    # and consumer uses keywords. Read with ``programs.view``, written with
    # ``programs.update`` (§20.9 — zero new permission codes).
    requires_placement_test: bool = False
    # R-2.2: the authoritative Subject → Program reference, carried on the read
    # side so a selector filters on structured data instead of a name-keyed
    # frontend map. ``None`` means "not recorded" and is exposed as such.
    subject_id: str | None = None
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
