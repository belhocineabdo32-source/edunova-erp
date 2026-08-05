from __future__ import annotations

"""Finance application package (ADR-035 §5).

Ratified command surface: CreateContract / CancelContract /
RecordPayment (one command per lifecycle edge — Execution Standard);
ratified queries (contract by id / by enrollment, invoice by id,
tenant lists, payments by invoice); the enrollment reference validator
(ADR-035 §6 — parity 404); post-commit event publication (ADR-035 §7).
"""