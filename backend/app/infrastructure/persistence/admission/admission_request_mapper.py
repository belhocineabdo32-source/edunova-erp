from __future__ import annotations

from datetime import UTC, datetime

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.identifiers import AdmissionRequestId
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.domains.admission.value_objects.applicant import Applicant
from app.domains.admission.value_objects.applicant_gender import ApplicantGender
from app.domains.admission.value_objects.guardian_data import GuardianData
from app.domains.admission.value_objects.guardian_relationship import (
    AdmissionGuardianRelationship,
)


def row_to_admission_request(row) -> AdmissionRequest:
    request = AdmissionRequest(
        id=AdmissionRequestId(row["id"]),
        tenant_id=row["tenant_id"],
        applicant=Applicant(
            first_name=row["first_name"],
            last_name=row["last_name"],
            email=row["email"],
            phone=row["phone"],
            first_name_ar=row["first_name_ar"],
            last_name_ar=row["last_name_ar"],
            # ACT-01: NULL stays None. A row written before the capture
            # existed reads back with no gender — the mapper is the last place
            # a default could sneak in, so it supplies none.
            gender=(
                ApplicantGender(row["gender"])
                if row["gender"] is not None
                else None
            ),
        ),
        guardian=(
            GuardianData(
                guardian_name=row["guardian_name"],
                guardian_phone=row["guardian_phone"],
            )
            if row["guardian_name"] is not None or row["guardian_phone"] is not None
            else None
        ),
        # ACT-27 (ADR-037 §18.6): read beside the free-text pair above, never
        # from it. The two representations are independent in both directions
        # — a row may carry both, either, or neither, and no absent value is
        # ever filled in from the other.
        guardian_id=row["guardian_id"],
        # ACT-01: read verbatim beside ``guardian_id``, never derived from it.
        # A referenced guardian with no captured relationship reads back as
        # exactly that — the state the materializer reports rather than fills.
        guardian_relationship=(
            AdmissionGuardianRelationship(row["guardian_relationship"])
            if row["guardian_relationship"] is not None
            else None
        ),
        program_id=row["program_id"],
        level_id=row["level_id"],
        subject_id=row["subject_id"],
        student_id=row["student_id"],
        enrollment_id=row["enrollment_id"],
        status=AdmissionStatus(row["status"]),
        next_follow_up_date=row["next_follow_up_date"],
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
    identity only (no snapshots — R-2).

    ``next_follow_up_date`` is written verbatim from the aggregate (ACT-19,
    ADR-033 §19.5): the aggregate assigned it from the attempt it appended,
    so the mapper neither computes it nor defaults it — a request with no
    open follow-up stores NULL and is absent from the follow-up queue.

    ``guardian_id`` is written verbatim too (ACT-27, ADR-037 §18.6), and the
    two free-text guardian columns are written from the ``GuardianData`` VO
    exactly as they were before this act. **No synchronisation happens in
    either direction**: the mapper does not fill ``guardian_name`` from a
    referenced guardian, and does not invent a ``guardian_id`` from a typed
    name. §18.6 forbids it as "neither a trigger, nor a mapper side effect,
    nor a backfill" — this function is the mapper side effect it names."""
    return {
        "id": str(request.id),
        "tenant_id": tenant_id,
        "first_name": request.applicant.first_name,
        "last_name": request.applicant.last_name,
        "email": request.applicant.email,
        "phone": request.applicant.phone,
        "first_name_ar": request.applicant.first_name_ar,
        "last_name_ar": request.applicant.last_name_ar,
        # ACT-01 — the name-token verbatim, or NULL. Zero translation: the
        # column is the ``gender`` PG type the Student BC owns, so what is
        # written here is what ``students.gender`` will hold.
        "gender": (
            request.applicant.gender.value
            if request.applicant.gender is not None
            else None
        ),
        "guardian_name": (
            request.guardian.guardian_name if request.guardian else None
        ),
        "guardian_phone": (
            request.guardian.guardian_phone if request.guardian else None
        ),
        "guardian_id": request.guardian_id,
        # ACT-01 — written verbatim from the aggregate, on the same terms as
        # ``guardian_id`` above: no synchronisation with the free-text pair,
        # and no value invented for a request that captured none.
        "guardian_relationship": (
            request.guardian_relationship.value
            if request.guardian_relationship is not None
            else None
        ),
        "program_id": request.program_id,
        "level_id": request.level_id,
        "subject_id": request.subject_id,
        "student_id": request.student_id,
        "enrollment_id": request.enrollment_id,
        "status": request.status.value,
        "next_follow_up_date": request.next_follow_up_date,
        "version": request.version,
        "created_at": request.created_at or datetime.now(UTC),
        "updated_at": request.updated_at or datetime.now(UTC),
    }
