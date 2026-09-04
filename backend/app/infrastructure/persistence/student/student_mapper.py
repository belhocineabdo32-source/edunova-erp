from __future__ import annotations

from datetime import datetime

from app.domains.student.entities.student import Gender, Student, StudentStatus
from app.domains.student.identifiers import StudentId


def _status_from_pg(value) -> StudentStatus:
    """PG label -> aggregate member (R-8: the PG enum stores the member
    NAMES verbatim — ``ACTIVE``/``SUSPENDED``/``GRADUATED``/
    ``TRANSFERRED``; zero translation; DTO casing is display mapping at
    the schema boundary only)."""
    return StudentStatus.from_pg(value)


def _gender_from_pg(value) -> Gender:
    return Gender.from_pg(value)


def row_to_student(row) -> Student:
    """Zero-translation mapper (ADR-037 §12): the ratified columns map
    1:1 (enums stored as PG name tokens — R-8). Restores BOTH the
    current version and the base version the row was read at
    (ConcurrencyToken P4 — BCMP-002/003/004/005/006/007/008/009 mapper
    precedent). ``school_id`` is not part of the aggregate (ADR-027
    mirror; tenant_id is authoritative)."""
    student = Student(
        id=StudentId(row["id"]),
        tenant_id=row["tenant_id"],
        student_code=row["student_code"],
        legacy_source_code=row.get("legacy_source_code"),
        first_name=row["first_name"],
        last_name=row["last_name"],
        first_name_ar=row.get("first_name_ar"),
        last_name_ar=row.get("last_name_ar"),
        gender=_gender_from_pg(row["gender"]),
        birth_date=row["birth_date"],
        email=row["email"],
        phone=row["phone"],
        address=row["address"],
        guardian_name=row["guardian_name"],
        guardian_phone=row["guardian_phone"],
        enrollment_date=row["enrollment_date"],
        status=_status_from_pg(row["status"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    student._version = row["version"]
    student._base_version = row["version"]
    return student


def student_to_row(student: Student, *, tenant_id: str) -> dict:
    """Aggregate -> storage row. ``tenant_id`` AND the legacy
    ``school_id`` are both written from the aggregate's tenant (ADR-027
    — school_id IS tenant_id; single writer, no drift — BCMP-008/009
    mapper precedent). Enums write their PG name-token verbatim (R-8)."""
    return {
        "id": str(student.id),
        "school_id": tenant_id,
        "student_code": student.student_code,
        "legacy_source_code": student.legacy_source_code,
        "first_name": student.first_name,
        "last_name": student.last_name,
        "first_name_ar": student.first_name_ar,
        "last_name_ar": student.last_name_ar,
        "gender": student.gender.name,
        "birth_date": student.birth_date,
        "email": student.email,
        "phone": student.phone,
        "address": student.address,
        "guardian_name": student.guardian_name,
        "guardian_phone": student.guardian_phone,
        "enrollment_date": student.enrollment_date,
        "status": student.status.name,
        "created_at": student.created_at,
        "updated_at": student.updated_at or datetime.now(),
        "tenant_id": tenant_id,
        "version": student.version,
    }