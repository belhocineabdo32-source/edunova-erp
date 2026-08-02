from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.engine import RowMapping

from app.domains.finance.aggregates.cash_session import CashSession
from app.domains.finance.entities.cash_movement import CashMovement
from app.domains.finance.value_objects.money import Money
from app.domains.shared.concurrency_token import ConcurrencyToken


def _money_to_float(m: Money) -> float:
    return float(m.amount)


def _float_to_money(v: float | None) -> Money:
    if v is None:
        return Money(amount=Decimal(0))
    return Money(amount=Decimal(str(v)))


def _movement_to_dict(m: CashMovement) -> dict:
    return {
        "id": m.id,
        "type": m.type.value if hasattr(m.type, "value") else m.type,
        "amount": _money_to_float(m.amount),
        "payment_id": m.payment_id,
        "recorded_at": m.recorded_at.isoformat() if m.recorded_at else None,
        "recorded_by": m.recorded_by,
        "notes": m.notes,
    }


def _dict_to_movement(d: dict) -> CashMovement:
    from app.domains.finance.value_objects.cash_movement_type import CashMovementType
    recorded_at = datetime.fromisoformat(d["recorded_at"]) if d.get("recorded_at") else datetime.now(timezone.utc)
    return CashMovement(
        id=d["id"],
        type=CashMovementType(d["type"]),
        amount=_float_to_money(d.get("amount", 0)),
        payment_id=d.get("payment_id"),
        recorded_at=recorded_at,
        recorded_by=d.get("recorded_by", ""),
        notes=d.get("notes"),
    )


def cash_session_to_row(session: CashSession) -> dict:
    return {
        "id": session.id,
        "cashier_id": session.cashier_id,
        "status": session.status,
        "opening_balance": _money_to_float(session.opening_balance),
        "closing_balance": _money_to_float(session.closing_balance) if session.closing_balance else None,
        "opened_at": session.opened_at,
        "closed_at": session.closed_at,
        "movements_json": json.dumps([_movement_to_dict(m) for m in session.movements]) if session.movements else "[]",
        "version": session.version,
    }


def row_to_cash_session(row: RowMapping) -> CashSession:
    session = CashSession(
        id=row["id"],
        cashier_id=row["cashier_id"],
        status=row.get("status", "OPEN"),
        opening_balance=_float_to_money(row.get("opening_balance")),
        opened_at=row.get("opened_at") or datetime.now(timezone.utc),
    )
    if row.get("closing_balance") is not None:
        object.__setattr__(session, "closing_balance", _float_to_money(row["closing_balance"]))
    if row.get("closed_at"):
        object.__setattr__(session, "closed_at", row["closed_at"])
    if row.get("movements_json"):
        movements_data = json.loads(row["movements_json"])
        object.__setattr__(session, "movements", [_dict_to_movement(m) for m in movements_data])
    _set_version(session, row)
    return session


def _set_version(session: CashSession, row: RowMapping) -> None:
    object.__setattr__(session, "_concurrency_token", ConcurrencyToken(version=row["version"]))
    object.__setattr__(session, "_base_token", ConcurrencyToken(version=row["version"]))
