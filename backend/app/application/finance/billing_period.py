"""Monthly billing period arithmetic (ADR-048, ``GC-1 = B``).

Pure functions, no I/O. ``Q1`` fixes the anchor as a calendar month and
``Q2`` fixes pro-ration to calendar days — never attendance, so Finance
never reads the Attendance BC (ADR-046/047 and the responsibility matrix).
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

_CENT = Decimal("0.01")


def month_bounds(day: date) -> tuple[date, date]:
    """First and last day of the calendar month containing ``day``."""
    start = day.replace(day=1)
    if start.month == 12:
        next_month = date(start.year + 1, 1, 1)
    else:
        next_month = date(start.year, start.month + 1, 1)
    return start, next_month - timedelta(days=1)


def period_bounds(period: str) -> tuple[date, date]:
    """Calendar bounds of a ``YYYY-MM`` period.

    Raises ``ValueError`` for anything else; the API validates the shape
    with a path pattern, and the handler re-checks defensively.
    """
    year_token, month_token = period.split("-")
    if len(year_token) != 4 or len(month_token) != 2:
        raise ValueError(f"Invalid billing period {period!r}")
    year = int(year_token)
    month = int(month_token)
    if not 1 <= month <= 12:
        raise ValueError(f"Invalid billing period {period!r}")
    return month_bounds(date(year, month, 1))


def _days(start: date, end: date) -> int:
    return (end - start).days + 1


def prorated_amount(
    net_monthly: Decimal,
    period_start: date,
    period_end: date,
    activation: date,
) -> Decimal | None:
    """Pro-rated amount for the portion of the period on/after activation.

    Returns ``None`` when the period ended before the contract existed, so
    the caller never bills a period that predates activation. Rounding is
    half-up to the cent (``Q10``). The caller clamps a negative result to
    zero (a discount larger than the monthly fee).
    """
    if period_end < activation:
        return None
    billable_start = max(period_start, activation)
    billable_days = _days(billable_start, period_end)
    total_days = _days(period_start, period_end)
    return (net_monthly * billable_days / total_days).quantize(
        _CENT, rounding=ROUND_HALF_UP
    )


def clamp_money(value: Decimal) -> Decimal:
    """Never emit a negative invoice amount (``Q9``/§6)."""
    return value if value > 0 else Decimal("0.00")
