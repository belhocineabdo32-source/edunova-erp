from __future__ import annotations

from decimal import Decimal

import pytest

from app.domains.shared.exceptions import InvariantViolation, ValidationError
from app.domains.shared.guard import Guard


class TestAgainstNull:
    def test_raises_on_none(self):
        with pytest.raises(ValidationError, match="field_name"):
            Guard.against_null(None, "field_name")

    def test_passes_on_value(self):
        Guard.against_null("hello", "field_name")
        Guard.against_null(0, "field_name")
        Guard.against_null(False, "field_name")
        Guard.against_null([], "field_name")


class TestAgainstEmpty:
    def test_raises_on_none(self):
        with pytest.raises(ValidationError, match="name"):
            Guard.against_empty(None, "name")

    def test_raises_on_empty_string(self):
        with pytest.raises(ValidationError, match="name"):
            Guard.against_empty("", "name")

    def test_raises_on_whitespace(self):
        with pytest.raises(ValidationError, match="name"):
            Guard.against_empty("   ", "name")

    def test_passes_on_non_empty(self):
        Guard.against_empty("hello", "name")


class TestAgainstNegative:
    def test_raises_on_negative_int(self):
        with pytest.raises(ValidationError, match="amount"):
            Guard.against_negative(-1, "amount")

    def test_raises_on_negative_float(self):
        with pytest.raises(ValidationError, match="amount"):
            Guard.against_negative(-0.01, "amount")

    def test_raises_on_negative_decimal(self):
        with pytest.raises(ValidationError, match="amount"):
            Guard.against_negative(Decimal(-5), "amount")

    def test_passes_on_zero(self):
        Guard.against_negative(0, "amount")

    def test_passes_on_positive(self):
        Guard.against_negative(42, "amount")
        Guard.against_negative(3.14, "amount")
        Guard.against_negative(Decimal(10), "amount")


class TestAgainstZeroOrNegative:
    def test_raises_on_zero(self):
        with pytest.raises(ValidationError, match="count"):
            Guard.against_zero_or_negative(0, "count")

    def test_raises_on_negative(self):
        with pytest.raises(ValidationError, match="count"):
            Guard.against_zero_or_negative(-5, "count")

    def test_passes_on_positive(self):
        Guard.against_zero_or_negative(1, "count")
        Guard.against_zero_or_negative(Decimal("0.01"), "count")


class TestAgainstNullOrEmpty:
    def test_raises_on_none(self):
        with pytest.raises(ValidationError, match="items"):
            Guard.against_null_or_empty(None, "items")

    def test_raises_on_empty_list(self):
        with pytest.raises(ValidationError, match="items"):
            Guard.against_null_or_empty([], "items")

    def test_raises_on_empty_dict(self):
        with pytest.raises(ValidationError, match="items"):
            Guard.against_null_or_empty({}, "items")

    def test_passes_on_non_empty(self):
        Guard.against_null_or_empty([1], "items")
        Guard.against_null_or_empty({"a": 1}, "items")
        Guard.against_null_or_empty("hello", "items")


class TestAgainst:
    def test_raises_on_true(self):
        with pytest.raises(ValidationError, match="status"):
            Guard.against(True, "status", "cannot transition")

    def test_raises_with_default_reason(self):
        with pytest.raises(ValidationError) as exc:
            Guard.against(True, "field")
        assert "field" in str(exc.value)
        assert "condition violated" in str(exc.value)

    def test_passes_on_false(self):
        Guard.against(False, "status", "cannot transition")


class TestAgainstInvariant:
    def test_raises_invariant_violation_on_true(self):
        with pytest.raises(InvariantViolation, match="INV-FIN-001"):
            Guard.against_invariant(True, "INV-FIN-001")

    def test_raises_with_detail(self):
        with pytest.raises(InvariantViolation) as exc:
            Guard.against_invariant(True, "INV-001", "balance must be positive")
        assert "INV-001" in str(exc.value)
        assert "balance must be positive" in str(exc.value)

    def test_passes_on_false(self):
        Guard.against_invariant(False, "INV-FIN-001")
