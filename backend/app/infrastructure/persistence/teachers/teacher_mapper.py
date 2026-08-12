from __future__ import annotations

from datetime import datetime

from app.domains.teachers.entities.teacher import Teacher
from app.domains.teachers.identifiers import TeacherId


def row_to_teacher(row) -> Teacher:
    """Zero-translation mapper (ADR-041 §12): the ratified columns map
    1:1 (no enums — RT-8 N/A; boolean ``is_active`` stored verbatim).
    Restores BOTH the current version and the base version the row was
    read at (ConcurrencyToken P4 — BCMP-002…012 mapper precedent).
    ``user_id`` = the legacy anchor FK (RT-4). ``tenant_id`` is
    authoritative (the legacy table has no ``school_id`` column — the
    additive carrier IS the tenant)."""
    entity = Teacher(
        id=TeacherId(row["id"]),
        tenant_id=row["tenant_id"],
        user_id=row["user_id"],
        employee_code=row["employee_code"],
        first_name=row["first_name"],
        last_name=row["last_name"],
        email=row["email"],
        phone=row["phone"],
        specialization=row["specialization"],
        qualification=row["qualification"],
        hire_date=row["hire_date"],
        salary=row["salary"],
        is_active=row["is_active"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    entity._version = row["version"]
    entity._base_version = row["version"]
    return entity


def teacher_to_row(entity: Teacher) -> dict:
    """Aggregate -> storage row. The tenant is written from the
    aggregate's ``tenant_id`` (ADR-027 — single writer, no drift;
    never client-supplied). The legacy audit columns ``created_by`` /
    ``updated_by`` stay NULL on every ratified write (legacy
    ``TeacherService`` parity — ADR-041 §9 request/response bodies
    unchanged)."""
    return {
        "id": str(entity.id),
        "user_id": entity.user_id,
        "employee_code": entity.employee_code,
        "first_name": entity.first_name,
        "last_name": entity.last_name,
        "email": entity.email,
        "phone": entity.phone,
        "specialization": entity.specialization,
        "qualification": entity.qualification,
        "hire_date": entity.hire_date,
        "salary": entity.salary,
        "is_active": entity.is_active,
        "created_at": entity.created_at,
        "updated_at": entity.updated_at or datetime.now(),
        "tenant_id": entity.tenant_id,
        "version": entity.version,
    }
