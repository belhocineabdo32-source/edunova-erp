from sqlalchemy.engine import RowMapping

from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.shared.identifier import EnrollmentId


def enrollment_to_row(enrollment: Enrollment) -> dict:
    return {
        "id": str(enrollment.id),
        "student_id": enrollment.student_id,
        "group_id": enrollment.group_id,
        "level_code": enrollment.level_code,
        "level_name": enrollment.level_name,
        "status": enrollment.status,
        "version": enrollment.version,
    }


def row_to_enrollment(row: RowMapping) -> Enrollment:
    enrollment = Enrollment(
        id=EnrollmentId(row["id"]),
        student_id=row["student_id"],
        group_id=row["group_id"],
        level_code=row["level_code"],
        level_name=row.get("level_name", ""),
        status=row["status"],
    )
    _set_version(enrollment, row)
    return enrollment


def _set_version(enrollment: Enrollment, row: RowMapping) -> None:
    object.__setattr__(
        enrollment, "_concurrency_token", ConcurrencyToken(version=row["version"]),
    )
    object.__setattr__(
        enrollment, "_base_token", ConcurrencyToken(version=row["version"]),
    )
