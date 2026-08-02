from __future__ import annotations

from enum import Enum


class CashMovementType(str, Enum):
    PAYMENT_RECEIVED = "PAYMENT_RECEIVED"
    DISBURSEMENT = "DISBURSEMENT"
    ADJUSTMENT = "ADJUSTMENT"
