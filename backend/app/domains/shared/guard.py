from __future__ import annotations

from collections.abc import Sized
from decimal import Decimal
from typing import Any

from app.domains.shared.exceptions import InvariantViolation, ValidationError


class Guard:
    @staticmethod
    def against_null(value: Any, field: str) -> None:
        if value is None:
            raise ValidationError(field, "must not be None")

    @staticmethod
    def against_empty(value: str | None, field: str) -> None:
        if not value or not value.strip():
            raise ValidationError(field, "must not be empty")

    @staticmethod
    def against_negative(value: float | Decimal, field: str) -> None:
        if value < 0:
            raise ValidationError(field, f"must not be negative, got {value}")

    @staticmethod
    def against_zero_or_negative(value: float | Decimal, field: str) -> None:
        if value <= 0:
            raise ValidationError(field, f"must be positive, got {value}")

    @staticmethod
    def against_null_or_empty(collection: Sized | None, field: str) -> None:
        if not collection:
            raise ValidationError(field, "must not be null or empty")

    @staticmethod
    def against(condition: bool, field: str, reason: str = "") -> None:
        if condition:
            raise ValidationError(field, reason or "condition violated")

    @staticmethod
    def against_invariant(condition: bool, invariant: str, detail: str = "") -> None:
        if condition:
            raise InvariantViolation(invariant, detail)
