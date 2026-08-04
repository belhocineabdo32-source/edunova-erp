from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.admission.value_objects.admission_status import AdmissionStatus


@dataclass(frozen=True)
class AdmissionRequestDTO:
    """Ratified read model (ADR-033 §5.2 — no version exposed at the API
    boundary; tenant_id carried on every DTO, ADR-027)."""

    id: str
    tenant_id: str
    first_name: str
    last_name: str
    program_id: str
    level_id: str
    status: AdmissionStatus
    email: str | None = None
    phone: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    student_id: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1


@dataclass(frozen=True)
class AdmissionNoteDTO:
    """Ratified read model (ADR-033 §5.3)."""

    id: str
    tenant_id: str
    admission_request_id: str
    content: str
    created_by: str | None = None
    created_at: datetime | None = None