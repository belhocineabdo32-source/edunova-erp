from __future__ import annotations

from enum import Enum


class BillingAccountStatus(str, Enum):
    """Billing-account lifecycle (ADR-049 §5) — OPEN / CLOSED only.

    CLOSED is terminal: there is no re-open command and no delete
    permission (ADR-049 §5). A closed account keeps its rows; only new
    payments, members and allocations are refused.
    """

    OPEN = "OPEN"
    CLOSED = "CLOSED"
