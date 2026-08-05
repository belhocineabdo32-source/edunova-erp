from __future__ import annotations

from enum import Enum


class InvoiceStatus(str, Enum):
    """Ratified Invoice lifecycle (ADR-035 §5) — the production
    ``invoicestatus`` enum verbatim (live PostgreSQL).

    PENDING         — invoice issued (create_contract issues the pair)
    PARTIALLY_PAID  — balance < amount (payment applied)
    PAID            — TERMINAL — balance == 0 (InvoiceSettled emitted)
    CANCELLED       — invoice voided (no ratified open command path)

    Rejected (ADR-035 §5): payment-request / overdue / sent machinery —
    invented vocabulary with zero production artifact.
    """

    PENDING = "PENDING"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    PAID = "PAID"
    CANCELLED = "CANCELLED"

    @classmethod
    def _valid_transitions(cls) -> dict[str, frozenset[str]]:
        # PENDING -> {PARTIALLY_PAID, PAID} and
        # PARTIALLY_PAID -> {PAID, PARTIALLY_PAID} are driven by
        # apply_payment (balance == 0 => PAID — production truth).
        return {
            cls.PENDING.value: frozenset(
                {cls.PARTIALLY_PAID.value, cls.PAID.value}
            ),
            cls.PARTIALLY_PAID.value: frozenset(
                {cls.PARTIALLY_PAID.value, cls.PAID.value}
            ),
            cls.PAID.value: frozenset(),
            cls.CANCELLED.value: frozenset(),
        }

    def can_transition_to(self, target: "InvoiceStatus") -> bool:
        return target.value in self._valid_transitions().get(self.value, frozenset())