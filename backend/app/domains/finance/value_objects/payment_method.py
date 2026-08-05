from __future__ import annotations

from enum import Enum


class PaymentMethod(str, Enum):
    """Ratified Payment method (ADR-035 §5) — the production
    ``paymentmethod`` enum verbatim (all 6 labels live in PostgreSQL)."""

    CASH = "CASH"
    CHEQUE = "CHEQUE"
    CARD = "CARD"
    BANK_TRANSFER = "BANK_TRANSFER"
    ONLINE = "ONLINE"
    WALLET = "WALLET"