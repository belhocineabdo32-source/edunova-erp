from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from app.domains.shared import ValueObject


class ConditionOperator(Enum):
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    GREATER_THAN = "greater_than"
    LESS_THAN = "less_than"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    IS_SET = "is_set"
    IS_NOT_SET = "is_not_set"
    TRUE = "true"
    FALSE = "false"


@dataclass(frozen=True, kw_only=True)
class ConditionType(ValueObject):
    field: str
    operator: ConditionOperator
    value: object | None = None

    def evaluate(self, context: dict) -> bool:
        actual = context.get(self.field)
        if self.operator == ConditionOperator.TRUE:
            return bool(actual) is True
        if self.operator == ConditionOperator.FALSE:
            return bool(actual) is False
        if self.operator == ConditionOperator.IS_SET:
            return actual is not None
        if self.operator == ConditionOperator.IS_NOT_SET:
            return actual is None
        if self.operator == ConditionOperator.EQUALS:
            return actual == self.value
        if self.operator == ConditionOperator.NOT_EQUALS:
            return actual != self.value
        if self.operator == ConditionOperator.GREATER_THAN:
            if actual is None or self.value is None:
                return False
            return actual > self.value
        if self.operator == ConditionOperator.LESS_THAN:
            if actual is None or self.value is None:
                return False
            return actual < self.value
        if self.operator == ConditionOperator.CONTAINS:
            if actual is None:
                return False
            return self.value in actual
        if self.operator == ConditionOperator.NOT_CONTAINS:
            if actual is None:
                return True
            return self.value not in actual
        return False
