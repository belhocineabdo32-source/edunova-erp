from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class AssessmentNote(Entity[UUID]):
    author: str
    content: str
    category: str | None = None
    audit_info: AuditInfo | None = None
