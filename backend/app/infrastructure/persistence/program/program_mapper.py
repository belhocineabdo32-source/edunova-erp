from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import RowMapping

from app.domains.academic.entities.assessment_plan import AssessmentPlan
from app.domains.academic.entities.book_package import BookPackage
from app.domains.academic.entities.level import Level
from app.domains.academic.entities.program import Program
from app.domains.academic.value_objects.book_price import BookPrice
from app.domains.academic.value_objects.level_code import LevelCode
from app.domains.academic.value_objects.program_code import ProgramCode
from app.domains.shared.concurrency_token import ConcurrencyToken

# ---------------------------------------------------------------------------
# Value Object mapping
# ---------------------------------------------------------------------------


def row_to_book_price(row: RowMapping, prefix: str = "") -> BookPrice | None:
    amount = row.get(f"{prefix}price_amount")
    if amount is None:
        return None
    return BookPrice(
        amount=Decimal(str(amount)),
        currency=row.get(f"{prefix}price_currency", "DZD"),
    )


def book_price_to_columns(price: BookPrice | None) -> dict:
    if price is None:
        return {"price_amount": None, "price_currency": None}
    return {
        "price_amount": float(price.amount),
        "price_currency": price.currency,
    }


# ---------------------------------------------------------------------------
# Domain → Persistence
# ---------------------------------------------------------------------------


def program_to_row(program: Program) -> dict:
    return {
        "id": program.id,
        "code": str(program.code) if program.code else "",
        "name": program.name,
        "status": program.status,
        "version": program.version,
        "updated_at": datetime.now(timezone.utc),
    }


def level_to_row(level: Level, program_id: str) -> dict:
    row: dict = {
        "id": str(level.id),
        "program_id": program_id,
        "sequence_number": level.sequence_number,
        "name": level.name,
        "code": str(level.code) if level.code else None,
        "book_package_id": None,
        "assessment_plan_id": None,
    }
    if level.book_package:
        row["book_package_id"] = str(level.book_package.id)
    if level.assessment_plan:
        row["assessment_plan_id"] = str(level.assessment_plan.id)
    return row


def book_package_to_row(package: BookPackage) -> dict:
    row: dict = {
        "id": str(package.id),
        "name": package.name,
        "description": package.description,
    }
    row.update(book_price_to_columns(package.price))
    return row


def assessment_plan_to_row(plan: AssessmentPlan) -> dict:
    return {
        "id": str(plan.id),
        "name": plan.name,
        "description": plan.description,
    }


# ---------------------------------------------------------------------------
# Persistence → Domain
# ---------------------------------------------------------------------------


def row_to_program(program_row: RowMapping, level_rows: list[RowMapping]) -> Program:
    levels = [_row_to_level(r) for r in level_rows]
    program = Program(
        id=program_row["id"],
        code=ProgramCode(value=program_row["code"]),
        name=program_row["name"],
        status=program_row["status"],
        levels=levels,
    )
    _set_version(program, program_row)
    return program


def row_to_program_no_levels(program_row: RowMapping) -> Program:
    program = Program(
        id=program_row["id"],
        code=ProgramCode(value=program_row["code"]),
        name=program_row["name"],
        status=program_row["status"],
        levels=[],
    )
    _set_version(program, program_row)
    return program


def _row_to_level(row: RowMapping) -> Level:
    code: LevelCode | None = None
    if row.get("code"):
        code = LevelCode(value=row["code"])

    book_package: BookPackage | None = None
    if row.get("book_package_id"):
        book_package = BookPackage(
            id=UUID(row["book_package_id"]),
            name=row.get("book_package_name", "") or "",
            description=row.get("book_package_description", "") or "",
            price=row_to_book_price(row, prefix="book_package_"),
        )

    assessment_plan: AssessmentPlan | None = None
    if row.get("assessment_plan_id"):
        assessment_plan = AssessmentPlan(
            id=UUID(row["assessment_plan_id"]),
            name=row.get("assessment_plan_name", "") or "",
            description=row.get("assessment_plan_description", "") or "",
        )

    return Level(
        id=UUID(row["id"]),
        program_id=row.get("program_id", ""),
        code=code,
        sequence_number=row["sequence_number"],
        name=row.get("name", ""),
        book_package=book_package,
        assessment_plan=assessment_plan,
    )


def _set_version(program: Program, row: RowMapping) -> None:
    object.__setattr__(program, "_concurrency_token", ConcurrencyToken(version=row["version"]))
    object.__setattr__(program, "_base_token", ConcurrencyToken(version=row["version"]))
