from __future__ import annotations

from enum import Enum


class ContractStatus(str, Enum):
    """Ratified Contract lifecycle (ADR-035 §5) — the production
    ``contractstatus`` enum verbatim (live PostgreSQL).

    DRAFT      — contract drafted (ratified; no draft path in the command
                 surface — legacy creation lands ACTIVE directly)
    ACTIVE     — legacy ``BillingService.create_contract`` always persisted
                 ACTIVE (production truth; the ratified CreateContract
                 command creates ACTIVE)
    COMPLETED  — contract fully executed
    CANCELLED  — TERMINAL — contract voided (CancelContract; guarded: no
                 invoice may carry recorded payments)

    Rejected (ADR-035 §5): any cash-session / payment-request / ledger
    status machine (invented vocabulary — no production artifact).
    """

    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"

    @classmethod
    def _valid_transitions(cls) -> dict[str, frozenset[str]]:
        # ACTIVE -> CANCELLED is the only ratified edge on the command
        # surface (CancelContract); DRAFT/COMPLETED edges stay closed —
        # no ratified command creates DRAFT or completes a contract.
        return {
            cls.DRAFT.value: frozenset(),
            cls.ACTIVE.value: frozenset({cls.CANCELLED.value}),
            cls.COMPLETED.value: frozenset(),
            cls.CANCELLED.value: frozenset(),
        }

    def can_transition_to(self, target: "ContractStatus") -> bool:
        return target.value in self._valid_transitions().get(self.value, frozenset())