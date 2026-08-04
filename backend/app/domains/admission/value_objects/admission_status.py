from __future__ import annotations

from enum import Enum


class AdmissionStatus(str, Enum):
    """Ratified Admission lifecycle (ADR-033 §7) — minimal set derived from
    the BCMP-006 Discovery evidence: the island's 9-state contact/
    recommendation/deferral pipeline is invented process with no runtime
    counterpart (Discovery §4, R-6; ADR-032 precedent).

    NEW      — request captured (the only creation semantics the island
               modeled; Discovery Matrix 2)
    ENROLLED — TERMINAL — entered ONLY on confirmed enrollment intake
               (ADR-033 §8 — the enrollment row exists, same-tenant probe;
               no dead ENROLLED)
    CANCELLED — TERMINAL — non-intake exit that closes the record
    """

    NEW = "NEW"
    ENROLLED = "ENROLLED"
    CANCELLED = "CANCELLED"

    @classmethod
    def _valid_transitions(cls) -> dict[str, frozenset[str]]:
        return {
            cls.NEW.value: frozenset({cls.ENROLLED.value, cls.CANCELLED.value}),
            cls.ENROLLED.value: frozenset(),
            cls.CANCELLED.value: frozenset(),
        }

    def can_transition_to(self, target: "AdmissionStatus") -> bool:
        return target.value in self._valid_transitions().get(self.value, frozenset())