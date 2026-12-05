from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.finance.read_models import StudentReferenceProbe
from app.models.student import Student


class SqlAlchemyStudentReferenceProbe(StudentReferenceProbe):
    """Same-tenant student existence probe (ADR-049 §3.2).

    Reads only ``students.id`` / ``students.school_id`` — the identity
    reference. Finance reads no academic state and writes nothing in the
    Students BC (ADR-035 §6 precedent).
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def exists(self, tenant_id: str, student_id: str) -> bool:
        row = self._session.execute(
            select(Student.id)
            .where(Student.id == student_id)
            .where(Student.school_id == tenant_id)
        ).first()
        return row is not None
