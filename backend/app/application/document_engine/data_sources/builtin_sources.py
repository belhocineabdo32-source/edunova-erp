"""ADR-045 T2 — built-in Typed Data Sources (TQ2).

Each source is a read-only, tenant-scoped retrieval service owned by its
domain (the Report Engine is a consumer only — §5). Sources use ONLY the
existing tenant-scoped domain repositories (or direct tenant-scoped reads
of the Finance tables for the read-only payment listing — Finance source
files are NOT touched; BR-FIN-035 preserved). No raw SQL from users, no
arbitrary ORM, no arbitrary Python (Q15).

Built-ins (T2 authorized use cases):
  * enrollment.student_roster    — enrolled students of a group
  * academic.group_list          — groups with academic anchors
  * academic.level_list          — levels (optionally by program/curriculum)
  * finance.payment_list         — payments (read-only; BR-FIN-035)
  * attendance.roster_sheet      — attendance-sheet roster (OPERATIONAL_FORM)
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.domains.document_engine.exceptions import InvalidBindingError
from app.domains.shared.identifier import GroupId
from app.infrastructure.persistence.enrollment.enrollment_repository import (
    SqlAlchemyEnrollmentRepository,
)
from app.infrastructure.persistence.enrollment.enrollment_table import (
    enrollment_table,
)
from app.infrastructure.persistence.finance.finance_tables import (
    financial_contracts_table,
    invoices_table,
    payments_table,
)
from app.infrastructure.persistence.group.group_repository import (
    SqlAlchemyGroupRepository,
)
from app.infrastructure.persistence.program.curriculum_repository import (
    SqlAlchemyCurriculumRepository,
)
from app.infrastructure.persistence.program.level_repository import (
    SqlAlchemyLevelRepository,
)
from app.infrastructure.persistence.program.program_repository import (
    SqlAlchemyProgramRepository,
)
from sqlalchemy import select
from sqlalchemy.orm import Session


def _require_params(parameters: dict[str, Any], required: list[str]) -> None:
    for name in required:
        if parameters.get(name) in (None, ""):
            raise InvalidBindingError(
                f"Parameter '{name}' is required for this data source"
            )


def _param(parameters: dict[str, Any], name: str, default=None):
    value = parameters.get(name, default)
    if value == "":
        return None
    return value


# ---------------------------------------------------------------------------
# Definition metadata (catalog rows are provisioned per tenant)
# ---------------------------------------------------------------------------

BUILTIN_SOURCES: dict[str, dict[str, Any]] = {
    "enrollment.student_roster": {
        "result_schema": {
            "rows": {
                "type": "list",
                "items": {
                    "type": "dict",
                    "fields": {
                        "student_code": {"type": "str", "nullable": True},
                        "first_name": {"type": "str"},
                        "last_name": {"type": "str"},
                        "status": {"type": "str", "nullable": True},
                        "enrolled_at": {"type": "datetime", "nullable": True},
                    },
                },
            }
        },
        "parameters": [
            {"name": "group_id", "type": "str", "required": True},
        ],
        "required_capability": "report.generate",
    },
    "academic.group_list": {
        "result_schema": {
            "rows": {
                "type": "list",
                "items": {
                    "type": "dict",
                    "fields": {
                        "code": {"type": "str"},
                        "name": {"type": "str"},
                        "status": {"type": "str", "nullable": True},
                        "subject_code": {"type": "str", "nullable": True},
                        "program_code": {"type": "str", "nullable": True},
                        "level_code": {"type": "str", "nullable": True},
                        "min_capacity": {"type": "int", "nullable": True},
                        "max_capacity": {"type": "int", "nullable": True},
                    },
                },
            }
        },
        "parameters": [
            {"name": "program_id", "type": "str"},
            {"name": "level_id", "type": "str"},
        ],
        "required_capability": "report.generate",
    },
    "academic.level_list": {
        "result_schema": {
            "rows": {
                "type": "list",
                "items": {
                    "type": "dict",
                    "fields": {
                        "code": {"type": "str"},
                        "name": {"type": "str"},
                        "program_code": {"type": "str", "nullable": True},
                        "curriculum_code": {"type": "str", "nullable": True},
                        "display_order": {"type": "int", "nullable": True},
                        "is_active": {"type": "bool", "nullable": True},
                    },
                },
            }
        },
        "parameters": [
            {"name": "program_id", "type": "str"},
            {"name": "curriculum_id", "type": "str"},
        ],
        "required_capability": "report.generate",
    },
    "finance.payment_list": {
        "result_schema": {
            "rows": {
                "type": "list",
                "items": {
                    "type": "dict",
                    "fields": {
                        "payment_id": {"type": "str"},
                        "invoice_id": {"type": "str"},
                        "amount": {"type": "decimal"},
                        "method": {"type": "str"},
                        "reference": {"type": "str", "nullable": True},
                        "paid_at": {"type": "datetime"},
                    },
                },
            }
        },
        "parameters": [
            {"name": "date_from", "type": "date"},
            {"name": "date_to", "type": "date"},
        ],
        "required_capability": "report.generate",
    },
    "finance.receipt_data": {
        "result_schema": {
            "payment_id": {"type": "str"},
            "invoice_id": {"type": "str"},
            "invoice_number": {"type": "str", "nullable": True},
            "invoice_status": {"type": "str", "nullable": True},
            "amount": {"type": "decimal"},
            "method": {"type": "str"},
            "reference": {"type": "str", "nullable": True},
            "paid_at": {"type": "datetime"},
            "currency": {"type": "str", "nullable": True},
            "contract_id": {"type": "str", "nullable": True},
            "enrollment_id": {"type": "str", "nullable": True},
            "student_name": {"type": "str", "nullable": True},
            "receipt_number": {"type": "str", "nullable": True},
        },
        "parameters": [
            {"name": "payment_id", "type": "str", "required": True},
        ],
        "required_capability": "receipt.generate",
    },
    "certificate.achievement_context": {
        "result_schema": {
            "certificate_number": {"type": "str", "nullable": True},
            "achievement_context_type": {"type": "str"},
            "context_ref": {"type": "str"},
            "student_name": {"type": "str", "nullable": True},
            "student_code": {"type": "str", "nullable": True},
            "level_code": {"type": "str", "nullable": True},
            "level_name": {"type": "str", "nullable": True},
            "issued_at": {"type": "datetime"},
        },
        "parameters": [
            {"name": "achievement_context_type", "type": "str", "required": True},
            {"name": "context_ref", "type": "str", "required": True},
            {"name": "student_id", "type": "str", "required": False},
        ],
        "required_capability": "certificate.issue",
    },
    "attendance.roster_sheet": {
        "result_schema": {
            "group_code": {"type": "str"},
            "subject_code": {"type": "str", "nullable": True},
            "program_code": {"type": "str", "nullable": True},
            "level_code": {"type": "str", "nullable": True},
            "students": {
                "type": "list",
                "items": {
                    "type": "dict",
                    "fields": {
                        "student_code": {"type": "str", "nullable": True},
                        "first_name": {"type": "str"},
                        "last_name": {"type": "str"},
                        "status": {"type": "str", "nullable": True},
                    },
                },
            },
        },
        "parameters": [
            {"name": "group_id", "type": "str", "required": True},
        ],
        "required_capability": "report.generate",
    },
}


# ---------------------------------------------------------------------------
# Retrieval services (read-only; domain-owned repositories)
# ---------------------------------------------------------------------------

def _students_by_ids(session: Session, tenant_id: str, student_ids: list[str]):
    if not student_ids:
        return {}
    from app.models.student import Student

    wanted = set(student_ids)
    # students are tenant-anchored via school_id (the certified legacy
    # shape — the ORM model matches both sqlite and PG schemas)
    rows = (
        session.query(Student)
        .filter(Student.id.in_(wanted), Student.school_id == tenant_id)
        .all()
    )
    return {s.id: s for s in rows}


def _student_roster(session: Session, tenant_id: str, parameters: dict[str, Any]) -> dict[str, Any]:
    _require_params(parameters, ["group_id"])
    group_id = str(parameters["group_id"])
    enrollments = SqlAlchemyEnrollmentRepository(
        session, tenant_id=tenant_id,
    ).list_by_group(group_id)
    by_id = _students_by_ids(
        session, tenant_id, [e.student_id for e in enrollments],
    )
    rows = []
    for enrollment in enrollments:
        student = by_id.get(enrollment.student_id)
        if student is None:
            continue
        rows.append(
            {
                "student_code": getattr(student, "student_code", None) or "",
                "first_name": student.first_name,
                "last_name": student.last_name,
                "status": getattr(enrollment, "status", None),
                "enrolled_at": enrollment.created_at,
            }
        )
    return {"rows": rows}


def _group_list(session: Session, tenant_id: str, parameters: dict[str, Any]) -> dict[str, Any]:
    groups = SqlAlchemyGroupRepository(session, tenant_id=tenant_id).list_by_tenant(tenant_id)
    programs = {p.id: p for p in SqlAlchemyProgramRepository(session, tenant_id=tenant_id).list_by_tenant(tenant_id)}
    levels = {lv.id: lv for lv in SqlAlchemyLevelRepository(session, tenant_id=tenant_id).list_by_tenant(tenant_id)}
    program_id = _param(parameters, "program_id")
    level_id = _param(parameters, "level_id")
    rows = []
    for group in groups:
        if program_id and group.program_id != program_id:
            continue
        if level_id and group.level_id != level_id:
            continue
        rows.append(
            {
                "code": group.code,
                "name": group.name,
                "status": getattr(group, "status", None),
                "subject_code": getattr(group, "subject_id", None),
                "program_code": programs.get(group.program_id).code if group.program_id in programs else None,
                "level_code": levels.get(group.level_id).code if group.level_id in levels else None,
                "min_capacity": getattr(group, "min_capacity", None),
                "max_capacity": getattr(group, "max_capacity", None),
            }
        )
    return {"rows": rows}


def _level_list(session: Session, tenant_id: str, parameters: dict[str, Any]) -> dict[str, Any]:
    levels = SqlAlchemyLevelRepository(session, tenant_id=tenant_id).list_by_tenant(tenant_id)
    curricula = {
        c.id: c
        for c in SqlAlchemyCurriculumRepository(session, tenant_id=tenant_id).list_by_tenant(tenant_id)
    }
    programs = {
        p.id: p
        for p in SqlAlchemyProgramRepository(session, tenant_id=tenant_id).list_by_tenant(tenant_id)
    }
    program_id = _param(parameters, "program_id")
    curriculum_id = _param(parameters, "curriculum_id")
    rows = []
    for level in levels:
        curriculum = curricula.get(level.curriculum_id)
        if curriculum is None:
            continue
        if program_id and curriculum.program_id != program_id:
            continue
        if curriculum_id and level.curriculum_id != curriculum_id:
            continue
        rows.append(
            {
                "code": level.code,
                "name": level.name,
                "program_code": programs.get(curriculum.program_id).code if curriculum.program_id in programs else None,
                "curriculum_code": curriculum.code,
                "display_order": level.display_order,
                "is_active": level.is_active,
            }
        )
    return {"rows": rows}


def _payment_list(session: Session, tenant_id: str, parameters: dict[str, Any]) -> dict[str, Any]:
    """Read-only tenant-scoped listing of payments (Finance source files
    untouched — BR-FIN-035 preserved: no mutation, no balance calc)."""
    rows_db = session.execute(
        select(payments_table)
        .where(payments_table.c.tenant_id == tenant_id)
        # ADR-049 Q6 — account payments (invoice_id IS NULL) have no
        # document contract; excluding them keeps this source identical
        # to its pre-ADR-049 shape.
        .where(payments_table.c.invoice_id.is_not(None))
        .order_by(payments_table.c.paid_at)
    ).mappings().all()
    date_from = _param(parameters, "date_from")
    date_to = _param(parameters, "date_to")
    if isinstance(date_from, datetime):
        date_from = date_from.date()
    if isinstance(date_to, datetime):
        date_to = date_to.date()
    rows = []
    for row in rows_db:
        paid_at = row["paid_at"]
        if date_from is not None and paid_at is not None and paid_at.date() < date_from:
            continue
        if date_to is not None and paid_at is not None and paid_at.date() > date_to:
            continue
        rows.append(
            {
                "payment_id": row["id"],
                "invoice_id": row["invoice_id"],
                "amount": row["amount"],
                "method": row["method"].value if hasattr(row["method"], "value") else str(row["method"]),
                "reference": row["reference"],
                "paid_at": paid_at,
            }
        )
    return {"rows": rows}


def _roster_sheet(session: Session, tenant_id: str, parameters: dict[str, Any]) -> dict[str, Any]:
    _require_params(parameters, ["group_id"])
    group_id = str(parameters["group_id"])
    groups = SqlAlchemyGroupRepository(session, tenant_id=tenant_id)
    group = groups.get_by_id(GroupId(group_id))
    if group is None:
        raise InvalidBindingError(f"Group {group_id} not found in tenant")
    enrollments = SqlAlchemyEnrollmentRepository(
        session, tenant_id=tenant_id,
    ).list_by_group(group_id)
    by_id = _students_by_ids(
        session, tenant_id, [e.student_id for e in enrollments],
    )
    rows = []
    for enrollment in enrollments:
        student = by_id.get(enrollment.student_id)
        if student is None:
            continue
        rows.append(
            {
                "student_code": getattr(student, "student_code", None) or "",
                "first_name": student.first_name,
                "last_name": student.last_name,
                "status": getattr(enrollment, "status", None),
            }
        )
    return {
        "group_code": group.code,
        "subject_code": group.subject_id,
        "program_code": group.program_id,
        "level_code": group.level_id,
        "students": rows,
    }


def _receipt_data(session: Session, tenant_id: str, parameters: dict[str, Any]) -> dict[str, Any]:
    """Authoritative Finance receipt data (read-only; BR-FIN-035 — no
    mutation, no balance calculation, no payment state ownership).

    Payment state semantics (documented per ADR-045 T5 §20): the Finance
    Payment model has NO separate confirmation status — a payment row
    created through the certified RecordPayment flow (with paid_at) IS
    the authoritative recorded/confirmed transaction. Receipt eligibility
    = the payment exists in the tenant. Invoice status (PENDING /
    PARTIALLY_PAID / PAID / CANCELLED) is carried as invoice-level
    context only.
    """
    _require_params(parameters, ["payment_id"])
    payment_id = str(parameters["payment_id"])
    payment = session.execute(
        select(payments_table)
        .where(payments_table.c.id == payment_id)
        .where(payments_table.c.tenant_id == tenant_id)
    ).mappings().first()
    if payment is None:
        raise InvalidBindingError(
            f"Payment {payment_id} not found in tenant (or not recorded)"
        )
    if payment["invoice_id"] is None:
        # ADR-049 Q6 — account payments carry no invoice and have no
        # receipt in this slice.
        raise InvalidBindingError(
            f"Payment {payment_id} is an account payment and has no receipt"
        )
    invoice = session.execute(
        select(invoices_table)
        .where(invoices_table.c.id == payment["invoice_id"])
        .where(invoices_table.c.tenant_id == tenant_id)
    ).mappings().first()
    contract = None
    enrollment_id = None
    if invoice is not None:
        contract = session.execute(
            select(financial_contracts_table)
            .where(financial_contracts_table.c.id == invoice["contract_id"])
            .where(financial_contracts_table.c.tenant_id == tenant_id)
        ).mappings().first()
        if contract is not None:
            enrollment_id = contract["enrollment_id"]
    student_name = None
    if enrollment_id is not None:
        enrollment = session.execute(
            select(enrollment_table)
            .where(enrollment_table.c.id == enrollment_id)
            .where(enrollment_table.c.tenant_id == tenant_id)
        ).mappings().first()
        if enrollment is not None:
            # students are tenant-anchored via school_id (legacy reality);
            # use the tenant-scoped domain repository (certified shape)
            student = _students_by_ids(
                session, tenant_id, [enrollment["student_id"]],
            ).get(enrollment["student_id"])
            if student is not None:
                student_name = (
                    f"{student.first_name} {student.last_name}".strip()
                )
    return {
        "payment_id": payment["id"],
        "invoice_id": payment["invoice_id"],
        "invoice_number": invoice["number"] if invoice is not None else None,
        "invoice_status": (
            invoice["status"].value if invoice is not None and hasattr(invoice["status"], "value") else (invoice["status"] if invoice is not None else None)
        ),
        "amount": payment["amount"],
        "method": payment["method"].value if hasattr(payment["method"], "value") else str(payment["method"]),
        "reference": payment["reference"],
        "paid_at": payment["paid_at"],
        "currency": contract["currency"] if contract is not None else None,
        "contract_id": invoice["contract_id"] if invoice is not None else None,
        "enrollment_id": enrollment_id,
        "student_name": student_name,
        "receipt_number": parameters.get("receipt_number"),
    }


def _certificate_achievement_context(
    session: Session, tenant_id: str, parameters: dict[str, Any],
) -> dict[str, Any]:
    """Achievement-context data for certificate issuance (ADR-045 T4).

    Consumes authoritative domain data only (student via the ORM model,
    level via the level repository — tenant-scoped). The certificate
    number is a document-engine concept and is injected AFTER resolve
    (never a query parameter). Course/workshop/training contexts have NO
    authoritative completion domain in the current model — documented
    gap; context_ref is carried as-is.
    """
    _require_params(parameters, ["achievement_context_type", "context_ref"])
    context_type = str(parameters["achievement_context_type"])
    context_ref = str(parameters["context_ref"])
    student_id = _param(parameters, "student_id")
    student_name = None
    student_code = None
    if student_id:
        from app.models.student import Student

        row = (
            session.query(Student)
            .filter(Student.id == student_id, Student.school_id == tenant_id)
            .first()
        )
        if row is not None:
            student_name = f"{row.first_name} {row.last_name}".strip()
            student_code = row.student_code
    level_code = None
    level_name = None
    if context_type == "LEVEL_COMPLETION":
        from app.domains.program.identifiers import LevelId
        from app.infrastructure.persistence.program.level_repository import (
            SqlAlchemyLevelRepository,
        )

        level = SqlAlchemyLevelRepository(session, tenant_id=tenant_id).get_by_id(
            LevelId(context_ref)
        )
        if level is not None:
            level_code = level.code.value if hasattr(level.code, "value") else str(level.code)
            level_name = level.name
    return {
        "certificate_number": None,
        "achievement_context_type": context_type,
        "context_ref": context_ref,
        "student_name": student_name,
        "student_code": student_code,
        "level_code": level_code,
        "level_name": level_name,
        "issued_at": datetime.now(),
    }


RETRIEVAL_SERVICES: dict[str, Any] = {
    "enrollment.student_roster": _student_roster,
    "finance.receipt_data": _receipt_data,
    "academic.group_list": _group_list,
    "academic.level_list": _level_list,
    "finance.payment_list": _payment_list,
    "attendance.roster_sheet": _roster_sheet,
    "certificate.achievement_context": _certificate_achievement_context,
}

