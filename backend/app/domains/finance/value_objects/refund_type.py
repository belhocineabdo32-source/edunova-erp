from __future__ import annotations

from enum import Enum


class RefundType(str, Enum):
    CASH_RETURN = "CASH_RETURN"
    CREDIT = "CREDIT"
