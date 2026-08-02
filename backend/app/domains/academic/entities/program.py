from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from app.domains.academic.events.assessment_plan_assigned import AssessmentPlanAssigned
from app.domains.academic.events.book_package_assigned import BookPackageAssigned
from app.domains.academic.events.level_created import LevelCreated
from app.domains.academic.events.level_removed import LevelRemoved
from app.domains.academic.events.program_archived import ProgramArchived
from app.domains.academic.events.program_created import ProgramCreated
from app.domains.academic.events.program_restored import ProgramRestored
from app.domains.academic.exceptions.invalid_level_sequence import (
    InvalidLevelSequenceError,
)
from app.domains.academic.value_objects.program_code import ProgramCode
from app.domains.academic.value_objects.program_status import ProgramStatus
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.concurrency_token import ConcurrencyToken

if TYPE_CHECKING:
    from app.domains.academic.entities.assessment_plan import AssessmentPlan
    from app.domains.academic.entities.book_package import BookPackage
    from app.domains.academic.entities.level import Level
    from app.domains.academic.policies.placement_policy import PlacementPolicy
    from app.domains.academic.policies.promotion_policy import PromotionPolicy


@dataclass(kw_only=True)
class Program(AggregateRoot[str]):
    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    code: ProgramCode
    name: str
    status: str = ProgramStatus.DRAFT
    levels: list[Level] = field(default_factory=list)
    promotion_policy: PromotionPolicy | None = None
    placement_policy: PlacementPolicy | None = None

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    @staticmethod
    def create(code: ProgramCode, name: str, program_id: str | None = None) -> Program:
        program = Program(
            id=program_id or str(uuid.uuid4()),
            code=code,
            name=name,
        )
        program.record_event(
            ProgramCreated(
                aggregate_id=program.id,
                aggregate_type="Program",
                program_id=program.id,
                code=str(code),
                name=name,
            )
        )
        return program

    def add_level(self, level: Level) -> None:
        if self.status == ProgramStatus.ARCHIVED:
            raise InvalidLevelSequenceError("Cannot add level to an archived program")
        if any(item.sequence_number == level.sequence_number for item in self.levels):
            raise InvalidLevelSequenceError(
                f"Level with sequence number {level.sequence_number} already exists"
            )
        level.program_id = self.id
        self.levels.append(level)
        code_str = str(level.code) if level.code else ""
        self._increment_version()
        self.record_event(
            LevelCreated(
                aggregate_id=self.id,
                aggregate_type="Program",
                level_id=str(level.id),
                program_id=self.id,
                code=code_str,
                sequence_number=level.sequence_number,
            )
        )

    def remove_level(self, level_id: str) -> None:
        if self.status == ProgramStatus.ARCHIVED:
            raise InvalidLevelSequenceError(
                "Cannot remove level from an archived program"
            )
        level = next((item for item in self.levels if str(item.id) == level_id), None)
        if not level:
            raise InvalidLevelSequenceError(f"Level {level_id} not found")
        self.levels = [item for item in self.levels if str(item.id) != level_id]
        code_str = str(level.code) if level.code else ""
        self._increment_version()
        self.record_event(
            LevelRemoved(
                aggregate_id=self.id,
                aggregate_type="Program",
                level_id=level_id,
                program_id=self.id,
                code=code_str,
                sequence_number=level.sequence_number,
            )
        )

    def assign_book_package_to_level(
        self, level_id: str, package: BookPackage
    ) -> None:
        if self.status == ProgramStatus.ARCHIVED:
            raise InvalidLevelSequenceError(
                "Cannot modify an archived program"
            )
        level = next((item for item in self.levels if str(item.id) == level_id), None)
        if not level:
            raise InvalidLevelSequenceError(f"Level {level_id} not found")
        level.assign_book_package(package)
        self._increment_version()
        self.record_event(
            BookPackageAssigned(
                aggregate_id=self.id,
                aggregate_type="Program",
                level_id=level_id,
                book_package_id=package.id,
                program_id=self.id,
            )
        )

    def assign_assessment_plan_to_level(
        self, level_id: str, plan: AssessmentPlan
    ) -> None:
        if self.status == ProgramStatus.ARCHIVED:
            raise InvalidLevelSequenceError(
                "Cannot modify an archived program"
            )
        level = next((item for item in self.levels if str(item.id) == level_id), None)
        if not level:
            raise InvalidLevelSequenceError(f"Level {level_id} not found")
        level.assign_assessment_plan(plan)
        self._increment_version()
        self.record_event(
            AssessmentPlanAssigned(
                aggregate_id=self.id,
                aggregate_type="Program",
                level_id=level_id,
                assessment_plan_id=plan.id,
                program_id=self.id,
            )
        )

    def activate(self) -> None:
        if self.status == ProgramStatus.ACTIVE:
            return
        if not ProgramStatus.can_transition_to(self.status, ProgramStatus.ACTIVE):
            raise InvalidLevelSequenceError(
                f"Cannot transition from {self.status} to ACTIVE"
            )
        if not self.levels:
            raise InvalidLevelSequenceError(
                "Cannot activate a program with no levels"
            )
        self.status = ProgramStatus.ACTIVE
        self._increment_version()

    def archive(self) -> None:
        if not ProgramStatus.can_transition_to(self.status, ProgramStatus.ARCHIVED):
            raise InvalidLevelSequenceError(
                f"Cannot transition from {self.status} to ARCHIVED"
            )
        self.status = ProgramStatus.ARCHIVED
        self._increment_version()
        self.record_event(
            ProgramArchived(
                aggregate_id=self.id,
                aggregate_type="Program",
                program_id=self.id,
                code=str(self.code),
            )
        )

    def restore(self) -> None:
        if not ProgramStatus.can_transition_to(self.status, ProgramStatus.ACTIVE):
            raise InvalidLevelSequenceError(
                f"Cannot transition from {self.status} to ACTIVE"
            )
        self.status = ProgramStatus.ACTIVE
        self._increment_version()
        self.record_event(
            ProgramRestored(
                aggregate_id=self.id,
                aggregate_type="Program",
                program_id=self.id,
                code=str(self.code),
            )
        )
