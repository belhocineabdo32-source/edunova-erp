from __future__ import annotations

from dataclasses import dataclass

from app.application.query import Query


@dataclass(frozen=True)
class ListGroupAssignmentsQuery(Query):
    tenant_id: str
    group_id: str | None = None
    teacher_id: str | None = None


@dataclass(frozen=True)
class ListTeacherCapabilitiesQuery(Query):
    tenant_id: str
    teacher_id: str | None = None
