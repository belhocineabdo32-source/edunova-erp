from __future__ import annotations

from datetime import UTC, datetime

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.identifiers import AdmissionRequestId
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.domains.admission.value_objects.applicant import Applicant
from app.domains.admission.value_objects.guardian_data import GuardianData


def row_to_admission_request(row) -> AdmissionRequest:
    request = AdmissionRequest(
        id=AdmissionRequestId(row["id"]),
        tenant_id=row["tenant_id"],
        applicant=Applicant(
            first_name=row["first_name"],
            last_name=row["last_name"],
            email=row["email"],
            phone=row["phone"],
        ),
        guardian=(
            GuardianData(
                guardian_name=row["guardian_name"],
                guardian_phone=row["guardian_phone"],
            )
            if row["guardian_name"] is not None or row["guardian_phone"] is not None
            else None
        ),
        program_id=row["program_id"],
        level_id=row["level_id"],
        student_id=row["student_id"],
        status=AdmissionStatus(row["status"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    # ConcurrencyToken (P4): restore BOTH the current version and the base
    # version the row was read at (BCMP-002/003/004/005 mapper precedent).
    request._version = row["version"]
    request._base_version = row["version"]
    return request


def admission_request_to_row(request: AdmissionRequest, *, tenant_id: str) -> dict:
    """Aggregate -> storage row. Zero-translation mapper (ADR-033 §12):
    ``tenant_id`` is written from the aggregate's tenant (ADR-027); status
    is the ``admissionstatus`` name-token verbatim; reference columns are
    identity only (no snapshots — R-2)."""
    return {
        "id": str(request.id),
        "tenant_id": tenant_id,
        "first_name": request.applicant.first_name,
        "last_name": request.applicant.last_name,
        "email": request.applicant.email,
        "phone": request.applicant.phone,
        "guardian_name": (
            request.guardian.guardian_name if request.guardian else None
        ),
        "guardian_phone": (
            request.guardian.guardian_phone if request.guardian else None
        ),
        "program_id": request.program_id,
        "level_id": request.level_id,
        "student_id": request.student_id,
        "status": request.status.value,
        "version": request.version,
        "created_at": request.created_at or datetime.now(UTC),
        "updated_at": request.updated_at or datetime.now(UTC),
    }