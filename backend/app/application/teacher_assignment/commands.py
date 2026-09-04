from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.command import Command


@dataclass(frozen=True)
class AssignGroupTeacherCommand(Command):
    """R2/R3/R4 — assign a Teacher to a Group with an interval and role."""

    tenant_id: str
    group_id: str
    teacher_id: str
    effective_from: date
    effective_to: date | None = None
    role: str = "PRIMARY"
    notes: str | None = None


@dataclass(frozen=True)
class EndGroupTeacherAssignmentCommand(Command):
    """R4 — close the current (open) assignment interval; never rewrite."""

    tenant_id: str
    assignment_id: str
    effective_to: date


@dataclass(frozen=True)
class SetTeacherSubjectCapabilityCommand(Command):
    """R1 — record that a teacher is capable/authorized for a Subject."""

    tenant_id: str
    teacher_id: str
    subject_id: str
    effective_from: date
    effective_to: date | None = None
    status: str = "ACTIVE"
    verified_by: str | None = None


@dataclass(frozen=True)
class EndTeacherSubjectCapabilityCommand(Command):
    """R1/R4 — close the current (open) capability interval."""

    tenant_id: str
    capability_id: str
    effective_to: date
