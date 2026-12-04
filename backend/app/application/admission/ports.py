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


class StudentIntakePort(ABC):
    """Ask the Student BC to materialize the Student a confirmed admission
    request is for, and return its identifier — ACT-01.

    **The same direction, one step earlier.** ``EnrollmentIntakePort`` above
    exists because Admission requests an enrollment and Enrollment creates it.
    This port exists for the identical reason one link earlier in the chain:
    ADR-033 §4 gives the ``students`` row to the Student BC, and ADR-033:169
    names the destination exactly — *"its own ratified application surface
    (ADR-029 domain extension / BCMP-002 modernized command set, **which owns
    student materialization**; the ``students`` row is legacy-ratified Student
    BC territory)"*. So Admission declares what it needs and never learns how,
    the adapter that knows how lives in ``app.infrastructure.integration``, and
    **E-1 is strengthened rather than weakened**: before ACT-01 Admission wrote
    no ``students`` row because nothing did; now it still writes none, and a
    Student exists.

    **Why this is a port and not the ``ConfirmAdmissionRequestHandler``
    importing ``CreateStudentHandler``.** Nothing under
    ``app/application/admission/`` or ``app/domains/admission/`` may import the
    Student write side — the same rule ACT-22 asserted with a test for the
    Enrollment write side. That rule is also what forces the two enum
    translations (``ApplicantGender`` -> ``Gender``,
    ``AdmissionGuardianRelationship`` -> ``GuardianRelationship``) into the
    adapter, which is the one place both vocabularies may legally be named.

    **Why synchronous, and not an event.** ADR-033 §8's ruling on the
    enrollment handoff applies verbatim — *"the event is the notification, not
    the trigger"* — and the failure argument is if anything sharper here: a
    post-commit subscriber cannot fail back into the transition that published
    it, so a Student created from an event could not be rolled back with the
    confirmation that asked for it. That is the partial state OWNER DECISION 3
    and ACT-01 test 16 forbid: a confirmed Admission with no Student, or a
    Student with no Admission.

    **What the contract deliberately excludes.**

    * **No ``student_code``.** The ratified ``STU-YYYY-NNNNNN`` series is
      generated inside the operation by ``IdentifierSequenceService``, exactly
      as ``EnrollmentIntakePort`` leaves ``ENR-YYYY-NNNNNN`` to the adapter. A
      caller-supplied code would let the intake path mint identifiers the
      Student BC's own route would not.
    * **No status, no enrollment_date defaulting, no financial contract.** The
      Student BC's ratified defaults stand; Admission chooses none of them.
    * **No gender default.** ``gender`` is REQUIRED on this port even though it
      is optional on the aggregate, and that asymmetry is the whole design:
      absence is resolved by the *caller* refusing and telling the operator
      what is missing, never by this port or its adapter picking a label.
      ``students.gender`` is NOT NULL and *"Do NOT silently fabricate a gender
      value"* is ratified — a port that accepted ``None`` would be the place
      the fabrication happened.

    Returns the Student's id on success. A failure is returned as the Student
    BC produced it, unmodified: Admission does not reinterpret another
    context's refusal, it reports it.
    """

    @abstractmethod
    def materialize_for_admission(
        self,
        *,
        tenant_id: str,
        first_name: str,
        last_name: str,
        gender: str,
        first_name_ar: str | None = None,
        last_name_ar: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        guardian_name: str | None = None,
        guardian_phone: str | None = None,
    ) -> Result[str, Failure]: ...

    @abstractmethod
    def link_guardian(
        self,
        *,
        tenant_id: str,
        student_id: str,
        guardian_id: str,
        relationship: str,
        created_by: str | None = None,
    ) -> Result[str, Failure]:
        """Link an already-materialized Student to the guardian the request
        references, with the relationship it captured.

        Separate from ``materialize_for_admission`` because the two are
        independently absent: a request may reference a guardian and not have
        materialized its Student yet, or materialize a Student and reference no
        guardian at all. Folding them together would force one to invent the
        other's inputs.

        **Idempotent, and it must not raise on the second call.** ADR-037
        §18.5's ``uq_student_guardian_pair`` allows one row per (tenant,
        student, guardian) and the Student BC's own handler answers 409 when
        the identical link already exists — correct for an operator clicking
        "link", wrong for a retried materialization. The adapter therefore
        probes the pair first and reports the existing link's id, so a retry
        creates no second row and raises no conflict.
        """
        ...
