from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import RowMapping

from app.domains.admission.entities.admission_note import AdmissionNote
from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.entities.contact_attempt import ContactAttempt
from app.domains.admission.entities.guardian import Guardian
from app.domains.admission.entities.person import Person
from app.domains.admission.value_objects.desired_level import DesiredLevel
from app.domains.admission.value_objects.desired_program import DesiredProgram
from app.domains.admission.value_objects.preferred_schedule import (
    PreferredSchedule,
)
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.shared.identifier import UserId

# ---------------------------------------------------------------------------
# Domain → Persistence
# ---------------------------------------------------------------------------


def request_to_row(request: AdmissionRequest) -> dict:
    person = request.person
    guardian = request.guardian
    dl = request.desired_level
    ps = request.preferred_schedule

    row: dict = {
        "id": request.id,
        "person_first_name": person.first_name,
        "person_last_name": person.last_name,
        "person_email": person.email,
        "person_phone": person.phone,
        "guardian_full_name": guardian.full_name if guardian else None,
        "guardian_relationship": guardian.relationship if guardian else None,
        "guardian_phone": guardian.phone if guardian else None,
        "guardian_email": guardian.email if guardian else None,
        "desired_program_code": request.desired_program.program_code,
        "desired_program_name": request.desired_program.program_name,
        "desired_level_code": dl.level_code if dl else None,
        "desired_level_name": dl.level_name if dl else None,
        "preferred_schedule_days": ",".join(ps.days) if ps else None,
        "preferred_schedule_time_slot": ps.time_slot if ps else None,
        "status": request.status,
        "source": request.source,
        "version": request.version,
        "updated_at": datetime.now(timezone.utc),
    }
    return row


def contact_attempt_to_row(attempt: ContactAttempt, request_id: str) -> dict:
    return {
        "id": str(attempt.id),
        "admission_request_id": request_id,
        "attempted_at": attempt.attempted_at,
        "result": attempt.result,
        "notes": attempt.notes,
    }


def note_to_row(note: AdmissionNote, request_id: str) -> dict:
    audit = note.audit_info or AuditInfo(created_at=datetime.now(timezone.utc))
    return {
        "id": str(note.id),
        "admission_request_id": request_id,
        "content": note.content,
        "created_by": str(audit.created_by) if audit.created_by else "",
        "created_at": audit.created_at,
    }


# ---------------------------------------------------------------------------
# Persistence → Domain
# ---------------------------------------------------------------------------


def row_to_request(request_row: RowMapping) -> AdmissionRequest:
    preferred_schedule: PreferredSchedule | None = None
    days_str = request_row.get("preferred_schedule_days")
    time_slot = request_row.get("preferred_schedule_time_slot")
    if days_str and time_slot:
        preferred_schedule = PreferredSchedule(
            days=tuple(days_str.split(",")) if days_str else (),
            time_slot=time_slot,
        )

    desired_level: DesiredLevel | None = None
    if request_row.get("desired_level_code") or request_row.get("desired_level_name"):
        desired_level = DesiredLevel(
            level_code=request_row.get("desired_level_code", "") or "",
            level_name=request_row.get("desired_level_name", "") or "",
        )

    guardian: Guardian | None = None
    if request_row.get("guardian_full_name"):
        guardian = Guardian(
            id=uuid4(),
            full_name=request_row["guardian_full_name"],
            relationship=request_row.get("guardian_relationship", "") or "",
            phone=request_row.get("guardian_phone", "") or "",
            email=request_row.get("guardian_email", "") or "",
        )

    person = Person(
        id=uuid4(),
        first_name=request_row.get("person_first_name", ""),
        last_name=request_row.get("person_last_name", ""),
        email=request_row.get("person_email", ""),
        phone=request_row.get("person_phone", ""),
    )

    request = AdmissionRequest(
        id=request_row["id"],
        person=person,
        desired_program=DesiredProgram(
            program_code=request_row["desired_program_code"],
            program_name=request_row["desired_program_name"],
        ),
        guardian=guardian,
        desired_level=desired_level,
        preferred_schedule=preferred_schedule,
        status=request_row.get("status", "NEW"),
        source=request_row.get("source", ""),
    )
    _set_version(request, request_row)
    return request


def row_to_contact_attempt(row: RowMapping) -> ContactAttempt:
    return ContactAttempt(
        id=UUID(row["id"]),
        attempted_at=row.get("attempted_at"),
        result=row.get("result", ""),
        notes=row.get("notes", ""),
    )


def row_to_note(row: RowMapping) -> AdmissionNote:
    created_by_str = row.get("created_by", "")
    created_by = UserId(created_by_str) if created_by_str else None
    return AdmissionNote(
        id=UUID(row["id"]),
        content=row.get("content", ""),
        audit_info=AuditInfo(
            created_at=row.get("created_at") or datetime.now(timezone.utc),
            created_by=created_by,
        ),
    )


def _set_version(request: AdmissionRequest, row: RowMapping) -> None:
    object.__setattr__(request, "_concurrency_token", ConcurrencyToken(version=row["version"]))
    object.__setattr__(request, "_base_token", ConcurrencyToken(version=row["version"]))
