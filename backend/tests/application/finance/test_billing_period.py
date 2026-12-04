"""ADR-048 (GC-1 = B) — monthly billing period arithmetic.

Pure-function tests for ``app.application.finance.billing_period``: the
calendar anchor (``Q1``), calendar-day pro-ration (``Q2``), half-up
rounding at the cent (``Q10``), the no-retroactive rule (``Q8``) and the
non-negative clamp.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from app.application.finance.billing_period import (
    clamp_money,
    month_bounds,
    period_bounds,
    prorated_amount,
)


class TestMonthBounds:
    def test_december_rolls_into_next_year(self) -> None:
        assert month_bounds(date(2026, 12, 4)) == (
            date(2026, 12, 1),
            date(2026, 12, 31),
        )

    def test_february_leap_year(self) -> None:
        assert month_bounds(date(2028, 2, 10)) == (
            date(2028, 2, 1),
            date(2028, 2, 29),
        )

    def test_february_non_leap_year(self) -> None:
        assert month_bounds(date(2026, 2, 1)) == (
            date(2026, 2, 1),
            date(2026, 2, 28),
        )


class TestPeriodBounds:
    def test_valid_period(self) -> None:
        assert period_bounds("2026-09") == (
            date(2026, 9, 1),
            date(2026, 9, 30),
        )

    @pytest.mark.parametrize(
        "period",
        ["2026-13", "2026-00", "2026-1", "26-01", "nope", "2026/01", ""],
    )
    def test_invalid_period_raises(self, period: str) -> None:
        with pytest.raises(ValueError):
            period_bounds(period)


class TestProratedAmount:
    def test_full_period_bills_the_whole_net(self) -> None:
        assert prorated_amount(
            Decimal("900.00"),
            date(2026, 1, 1),
            date(2026, 1, 31),
            date(2026, 1, 1),
        ) == Decimal("900.00")

    def test_mid_month_activation_prorates_calendar_days(self) -> None:
        # 16 billable days of 31 (activation on the 16th, inclusive).
        assert prorated_amount(
            Decimal("930.00"),
            date(2026, 1, 1),
            date(2026, 1, 31),
            date(2026, 1, 16),
        ) == Decimal("480.00")

    def test_period_before_activation_is_not_billed(self) -> None:
        assert (
            prorated_amount(
                Decimal("900.00"),
                date(2026, 1, 1),
                date(2026, 1, 31),
                date(2026, 2, 1),
            )
            is None
        )

    def test_rounding_is_half_up_at_the_cent(self) -> None:
        # 0.04 * 1 / 8 = 0.005 -> 0.01 half-up (banker's rounding: 0.00).
        assert prorated_amount(
            Decimal("0.04"),
            date(2026, 1, 1),
            date(2026, 1, 8),
            date(2026, 1, 8),
        ) == Decimal("0.01")

    def test_negative_discount_net_clamps_to_zero(self) -> None:
        prorated = prorated_amount(
            Decimal("-10.00"),
            date(2026, 1, 1),
            date(2026, 1, 31),
            date(2026, 1, 1),
        )
        assert prorated == Decimal("-10.00")
        assert clamp_money(prorated) == Decimal("0.00")

    def test_clamp_keeps_positive_values(self) -> None:
        assert clamp_money(Decimal("12.34")) == Decimal("12.34")
