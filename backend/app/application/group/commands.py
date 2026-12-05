from dataclasses import dataclass
from typing import Any

from app.application.command import Command
from app.domains.shared.identifier import GroupId


@dataclass(frozen=True)
class CreateGroupCommand(Command):
    tenant_id: str
    subject_id: str
    code: str
    name: str
    # D2 optional academic depth — absent means the real structure has no
    # Program/Level; no fallback is invented.
    program_id: str | None = None
    level_id: str | None = None
    # S4 (F-DP-03) — logical book package assigned by the group.
    book_package_id: str | None = None
    # RATIFIED identifier system: canonical Educational Segment
    # (K/T/S/GA) + historical/source-system code preserved separately.
    segment: str | None = None
    legacy_source_code: str | None = None
    branch: str | None = None
    min_capacity: int = 1
    max_capacity: int = 30


@dataclass(frozen=True)
class UpdateGroupCommand(Command):
    group_id: GroupId
    changes: dict[str, Any]


@dataclass(frozen=True)
class TransitionGroupCommand(Command):
    group_id: GroupId
    target_status: str


@dataclass(frozen=True)
class DeleteGroupCommand(Command):
    group_id: GroupId
