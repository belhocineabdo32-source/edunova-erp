from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class AdmissionNote(Entity[UUID]):
    content: str = ""
    audit_info: AuditInfo | None = None
