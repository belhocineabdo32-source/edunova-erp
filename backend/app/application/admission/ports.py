"""Outbound ports declared by the Admission application layer.

ACT-22 — the enrollment handoff ordering (ADR-033 §8, Product Truth §7 E-1,
§26, §29 OD-1 item 7).

**The direction this file exists to enforce.** Admission *requests* an
enrollment; the Enrollment BC *creates* it. Before ACT-22 the shipped intake
inverted that: the operator had to create the enrollment through
``POST /enrollments`` first and then hand its id to
``POST /admission-requests/{id}/enroll``, so Admission could only ever
*confirm* a row somebody else had already made. The documented direction is
the other way round.

**Why a port, and not an import.** E-1 is the most consistently honoured
boundary in the product: Admission writes nothing to ``students`` or
``enrollments`` (ADR-033 §4 canonical ownership). Restoring the ordering must
not weaken that. So the Admission application layer declares *what it needs*
— "please create the enrollment this request is for, and tell me its id" —
and never learns *how*. The adapter that knows how lives outside both bounded
contexts, in ``app.infrastructure.integration``, and it satisfies the request
by calling the Enrollment BC's **own ratified application surface** with the
same wiring ``POST /enrollments`` uses. Consequently:

* nothing under ``app/application/admission/`` or ``app/domains/admission/``
  imports the Enrollment write side — asserted by a test, not by convention;
* an enrollment created *through* Admission is indistinguishable from one
  created *by* Enrollment, because it is created by the same handler;
* the Enrollment BC's eleven-state lifecycle (ADR-029) stays exclusively its
  own — Admission's only enrollment-adjacent transition is still the single
  terminal ``CONFIRMED -> ENROLLED`` (§19.4).

**Why synchronous, and not an event.** ADR-033 §8 rules it directly: "The
intake **execution** in BCMP-006 is a synchronous application-layer
composition through the Enrollment BC surface; the event is the notification,
not the trigger." ``EnrollmentRequested`` is published post-commit and stays
the notification. Triggering the creation *from* that event would also make
the handoff unverifiable: a post-commit subscriber cannot fail back into the
transition it was published by, so a failed creation would leave the request
ENROLLED with no enrollment — precisely the dead ``ENROLLED`` R-3 forbids.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.shared.result import Failure, Result


class EnrollmentIntakePort(ABC):
    """Ask the Enrollment BC to create the enrollment a confirmed admission
    request is for, and return its identifier.

    The contract is deliberately narrow — it is the *request*, not the
    enrollment model:

    * every argument is something the admission request already knows (or
      that the operator supplied because the request never captured it);
    * **no group** is passed. Opening a group is E-5 and belongs to
      Enrollment; ACT-22 creates none (field 14). The enrollment is created
      group-less and Enrollment assigns a group on its own surface.
    * **no status** is passed. The ratified initial state is the Enrollment
      BC's default, not Admission's choice.
    * **no financial contract** is implied. F-10 requires that Admission
      never owns Finance, and Study-Contract auto-creation is NOT_DECIDED
      (BR-FIN-008/034) — so the handoff triggers nothing in Finance.

    Returns the new enrollment's id on success. A failure is returned as the
    Enrollment BC produced it, unmodified: Admission does not reinterpret
    another context's refusal, it reports it.
    """

    @abstractmethod
    def create_for_admission(
        self,
        *,
        tenant_id: str,
        student_id: str,
        subject_id: str,
        program_id: str,
        level_id: str,
    ) -> Result[str, Failure]: ...
