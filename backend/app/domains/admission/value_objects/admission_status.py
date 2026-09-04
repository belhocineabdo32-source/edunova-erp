from __future__ import annotations

from enum import Enum


class AdmissionStatus(str, Enum):
    """Authorized Admission lifecycle — **ADR-033 §19.3 (Amendment A1,
    2026-08-24)**, which SUPERSEDES the three-state set of §7.

    ACT-17 implements the nine authorized codes and nothing else. The
    codes are the ADM-000 nine, retained verbatim (§19.3); six of them are
    already named in Product Truth §3.2 stage 3. Every state answers to a
    stage of the owner's workflow chain (§29 OD-1) — no state exists
    without one:

    NEW               — request captured; preliminary registration is free
    WAITING           — the waiting/follow-up pool; a request may stay here
                        indefinitely (BR-107). NOT terminal
    CONTACT_SCHEDULED — a contact attempt is planned for a date
    CONTACTED         — an attempt was made and its result recorded
    DEFERRED          — the applicant REMAINS in history (OD-1 item 4) and
                        may be requeued. NOT terminal
    CONFIRMED         — management accepted; no enrollment exists yet
    DECLINED          — TERMINAL; the record remains in history
    CANCELLED         — TERMINAL; retained from the previous model unchanged
    ENROLLED          — TERMINAL; entered ONLY on confirmed enrollment
                        intake (ADR-033 §8 — untouched by A1)

    Placement, demand recommendation and management decision deliberately
    produce NO state (§19.3): they are separate records referenced by the
    request, never statuses of it.
    """

    NEW = "NEW"
    WAITING = "WAITING"
    CONTACT_SCHEDULED = "CONTACT_SCHEDULED"
    CONTACTED = "CONTACTED"
    DEFERRED = "DEFERRED"
    CONFIRMED = "CONFIRMED"
    DECLINED = "DECLINED"
    CANCELLED = "CANCELLED"
    ENROLLED = "ENROLLED"

    @classmethod
    def _valid_transitions(cls) -> dict[str, frozenset[str]]:
        """The **exhaustive** ADR-033 §19.4 matrix. An edge absent here is
        rejected — there is no reopen edge out of a terminal state, and no
        command (including an administrative one) may add one."""
        return {
            cls.NEW.value: frozenset(
                {
                    cls.WAITING.value,
                    cls.CONTACT_SCHEDULED.value,
                    cls.CONFIRMED.value,
                    cls.DEFERRED.value,
                    cls.DECLINED.value,
                    cls.CANCELLED.value,
                }
            ),
            cls.WAITING.value: frozenset(
                {
                    cls.CONTACT_SCHEDULED.value,
                    cls.CONTACTED.value,
                    cls.CONFIRMED.value,
                    cls.DEFERRED.value,
                    cls.DECLINED.value,
                    cls.CANCELLED.value,
                }
            ),
            cls.CONTACT_SCHEDULED.value: frozenset(
                {
                    cls.CONTACTED.value,
                    cls.WAITING.value,
                    cls.DEFERRED.value,
                    cls.DECLINED.value,
                    cls.CANCELLED.value,
                }
            ),
            cls.CONTACTED.value: frozenset(
                {
                    cls.WAITING.value,
                    cls.CONTACT_SCHEDULED.value,
                    cls.CONFIRMED.value,
                    cls.DEFERRED.value,
                    cls.DECLINED.value,
                    cls.CANCELLED.value,
                }
            ),
            cls.DEFERRED.value: frozenset(
                {
                    cls.WAITING.value,
                    cls.CONTACT_SCHEDULED.value,
                    cls.DECLINED.value,
                    cls.CANCELLED.value,
                }
            ),
            cls.CONFIRMED.value: frozenset(
                {cls.ENROLLED.value, cls.CANCELLED.value}
            ),
            cls.ENROLLED.value: frozenset(),
            cls.DECLINED.value: frozenset(),
            cls.CANCELLED.value: frozenset(),
        }

    @classmethod
    def terminal(cls) -> frozenset["AdmissionStatus"]:
        """ENROLLED, DECLINED, CANCELLED — stated once (§19.4). WAITING and
        DEFERRED are deliberately NOT terminal (OD-1 item 4)."""
        return frozenset({cls.ENROLLED, cls.DECLINED, cls.CANCELLED})

    @property
    def is_terminal(self) -> bool:
        return self in self.terminal()

    def can_transition_to(self, target: "AdmissionStatus") -> bool:
        return target.value in self._valid_transitions().get(self.value, frozenset())
