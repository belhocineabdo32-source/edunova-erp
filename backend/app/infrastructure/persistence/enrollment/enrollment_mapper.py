"""Enrollment persistence mapping — ADR-029 §7.4 / §9.

Status vocabulary is the ONLY translation in the mapper. The production PG
type ``enrollmentstatus`` stores the enum NAMES (e.g. 'ACTIVE', 'DRAFT') —
verified against the live type labels. The DDD storage vocabulary therefore
uses name tokens for all 11 states:

* domain -> storage (write): identity for the 9 shared states
  (WAITING_PLACEMENT/ACTIVE/PAUSED/...), 'PENDING'/'PROMOTED'/'WITHDRAWN'/
  'FAILED' for the ADR-029-additive states (members added to the PG type by
  the BCMP-002 migration). Legacy ORM readers (attendance BC) resolve every
  token back to a Python member on PG and sqlite.
* storage -> domain (read): 'DRAFT' -> PENDING and 'GRADUATED' -> COMPLETED
  (ADR-029 §7.4 documented equivalences); identity otherwise.

Reference mapping: ``current_group_id`` (production column) <-> ``group_id``
(aggregate). ``school_id`` = ``tenant_id`` (ADR-027 1:1, same values).
"""

from enum import Enum

from sqlalchemy.engine import RowMapping

from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.entities.group_assignment import GroupAssignment
from app.domains.enrollment.value_objects.enrollment_status import EnrollmentStatus
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.shared.identifier import EnrollmentId

# Domain -> storage (write): name tokens (PG type labels)
_STATUS_TO_STORAGE: dict[str, str] = {
    EnrollmentStatus.PENDING: "PENDING",
    EnrollmentStatus.WAITING_PLACEMENT: "WAITING_PLACEMENT",
    EnrollmentStatus.WAITING_PAYMENT: "WAITING_PAYMENT",
    EnrollmentStatus.ACTIVE: "ACTIVE",
    EnrollmentStatus.PAUSED: "PAUSED",
    EnrollmentStatus.PROMOTED: "PROMOTED",
    EnrollmentStatus.TRANSFERRED: "TRANSFERRED",
    EnrollmentStatus.WITHDRAWN: "WITHDRAWN",
    EnrollmentStatus.FAILED: "FAILED",
    EnrollmentStatus.CANCELLED: "CANCELLED",
    EnrollmentStatus.COMPLETED: "COMPLETED",
}

# Storage -> domain (read); equivalences per ADR-029 §7.4. Defensive entries
# for legacy lowercase tokens kept for robustness on mixed-historical data.
_STORAGE_TO_STATUS: dict[str, str] = {
    "DRAFT": EnrollmentStatus.PENDING,
    "GRADUATED": EnrollmentStatus.COMPLETED,
    "PENDING": EnrollmentStatus.PENDING,
    "WAITING_PLACEMENT": EnrollmentStatus.WAITING_PLACEMENT,
    "WAITING_PAYMENT": EnrollmentStatus.WAITING_PAYMENT,
    "ACTIVE": EnrollmentStatus.ACTIVE,
    "PAUSED": EnrollmentStatus.PAUSED,
    "PROMOTED": EnrollmentStatus.PROMOTED,
    "TRANSFERRED": EnrollmentStatus.TRANSFERRED,
    "WITHDRAWN": EnrollmentStatus.WITHDRAWN,
    "FAILED": EnrollmentStatus.FAILED,
    "CANCELLED": EnrollmentStatus.CANCELLED,
    "COMPLETED": EnrollmentStatus.COMPLETED,
    "draft": EnrollmentStatus.PENDING,
    "pending": EnrollmentStatus.PENDING,
    "active": EnrollmentStatus.ACTIVE,
    "paused": EnrollmentStatus.PAUSED,
    "promoted": EnrollmentStatus.PROMOTED,
    "withdrawn": EnrollmentStatus.WITHDRAWN,
    "failed": EnrollmentStatus.FAILED,
    "cancelled": EnrollmentStatus.CANCELLED,
    "completed": EnrollmentStatus.COMPLETED,
    "graduated": EnrollmentStatus.COMPLETED,
}

# Terminal storage tokens (name vocabulary) — open-enrollment invariant
# (ADR-029 §6.5) and the partial unique index predicate.
TERMINAL_STORAGE_STATUSES: tuple[str, ...] = (
    "COMPLETED", "CANCELLED", "TRANSFERRED", "GRADUATED",
    "PROMOTED", "WITHDRAWN", "FAILED",
)


def status_to_storage(status: str) -> str:
    return _STATUS_TO_STORAGE.get(status, status)


def status_from_storage(value: str | Enum) -> str:
    # SQLAlchemy returns the legacy Python enum member on the production read
    # path. Its name is the PG/API storage token, while its value is the
    # lowercase legacy Python value; normalize to the storage token first.
    token = value.name if isinstance(value, Enum) else value
    return _STORAGE_TO_STATUS.get(token, token)


def enrollment_to_row(enrollment: Enrollment, tenant_id: str | None = None) -> dict:
    return {
        "id": str(enrollment.id),
        "school_id": tenant_id or enrollment.tenant_id,
        "tenant_id": tenant_id or enrollment.tenant_id,
        "student_id": enrollment.student_id,
        "subject_id": enrollment.subject_id,
        "program_id": enrollment.program_id,
        "level_id": enrollment.level_id,
        "current_group_id": enrollment.group_id,
        "level_code": enrollment.level_code,
        "level_name": enrollment.level_name,
        "enrollment_number": enrollment.enrollment_number,
        "status": status_to_storage(enrollment.status),
        "version": enrollment.version,
    }


def row_to_enrollment(
    row: RowMapping,
    assignments: list[GroupAssignment] | None = None,
) -> Enrollment:
    enrollment = Enrollment(
        id=EnrollmentId(row["id"]),
        student_id=row["student_id"],
        subject_id=row["subject_id"],
        program_id=row["program_id"],
        level_id=row["level_id"],
        tenant_id=row["tenant_id"] or row["school_id"],
        group_id=row["current_group_id"],
        level_code=row.get("level_code", "") or "",
        level_name=row.get("level_name", "") or "",
        enrollment_number=row.get("enrollment_number"),
        status=status_from_storage(row["status"]),
        created_at=row.get("created_at"),
        updated_at=row.get("updated_at"),
    )
    if assignments:
        enrollment.group_assignments = assignments
    _set_version(enrollment, row)
    return enrollment


def _set_version(enrollment: Enrollment, row: RowMapping) -> None:
    object.__setattr__(
        enrollment, "_concurrency_token", ConcurrencyToken(version=row["version"]),
    )
    object.__setattr__(
        enrollment, "_base_token", ConcurrencyToken(version=row["version"]),
    )


def assignment_to_row(
    assignment: GroupAssignment, tenant_id: str
) -> dict:
    return {
        "id": assignment.id,
        "enrollment_id": str(assignment.enrollment_id),
        "group_id": assignment.group_id,
        "assigned_at": assignment.assigned_at,
        "ended_at": assignment.ended_at,
        "tenant_id": tenant_id,
    }


def row_to_assignment(row: RowMapping) -> GroupAssignment:
    assignment = GroupAssignment(
        id=row["id"],
        enrollment_id=EnrollmentId(row["enrollment_id"]),
        group_id=row["group_id"],
        assigned_at=row["assigned_at"],
        ended_at=row["ended_at"],
        _persisted=True,
    )
    return assignment
