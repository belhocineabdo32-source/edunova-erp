from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.command import Command
from app.domains.student.entities.student import Gender
from app.domains.student.value_objects.guardian_relationship import (
    GuardianRelationship,
)


@dataclass(frozen=True)
class CreateStudentCommand(Command):
    """Ratified command (ADR-037 §5) — POST /students.

    Tenant comes from the ambient ICurrentUser (ADR-027). Duplicate
    ``student_code`` within the tenant -> CONFLICT 409 (R-2 — legacy
    service-level parity; dual-enforced by the new live PG unique
    ``uq_students_school_id_student_code``). Created students land
    ``status=ACTIVE`` (legacy model default — the DTO carries no
    ``status`` field)."""

    tenant_id: str
    student_code: str
    first_name: str
    last_name: str
    gender: Gender
    # GO — EXECUTE — Arabic Name Fields (2026-08-20): independent, NULLABLE
    # Arabic identity attributes. Not derived from / transliterated out of
    # first_name/last_name; accepted as Unicode; never auto-generated.
    first_name_ar: str | None = None
    last_name_ar: str | None = None
    # RATIFIED identifier system: historical/source-system code preserved
    # separately from the canonical generated STU-YYYY-NNNNNN.
    legacy_source_code: str | None = None
    birth_date: date | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    enrollment_date: date | None = None


@dataclass(frozen=True)
class UpdateStudentCommand(Command):
    """Ratified command (ADR-037 §5) — PUT /students/{id}.

    Field edits + the status lifecycle edge (deactivate replaces delete
    — ADR-037 R-1; reactivate restores). Deactivation is guarded at the
    application layer (ADR-037 R-3 deactivate-guard): a student
    referenced by any non-terminal Enrollment, any Admission request,
    or any Assessment roster row cannot be deactivated (raw COUNT probe
    -> ConflictError -> 409). Lifecycle is ACTIVE <-> INACTIVE ONLY —
    transitions between non-ACTIVE states are rejected (400 VALIDATION;
    no status machine, ADR-037 §5)."""

    tenant_id: str
    student_id: str
    student_code: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    # GO — EXECUTE — Arabic Name Fields (2026-08-20): independent, NULLABLE.
    first_name_ar: str | None = None
    last_name_ar: str | None = None
    gender: Gender | None = None
    birth_date: date | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    status: str | None = None


# --------------------------------------------------------------------------
# ACT-26 — guardian identity and the guardian-student link.
# ADR-037 §18.8 releases EXACTLY four commands: RegisterGuardian,
# UpdateGuardian, LinkGuardianToStudent, UnlinkGuardianFromStudent. The list
# is complete — no MergeGuardians (§18.10 item 1), no DeleteGuardian (item
# 2), no SetPrimaryGuardian (item 4), and no backfill command (item 8).
# Every one is gated by the ratified three-code family (§18.9 — zero new
# permission codes).
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class RegisterGuardianCommand(Command):
    """``RegisterGuardian`` (ADR-037 §18.8) — POST /guardians.

    Tenant comes from the ambient ICurrentUser (ADR-027), never the client.
    Permission: ``students.create`` (§18.9).

    **No duplicate probe.** Unlike ``CreateStudentCommand``, which has
    ``student_code`` uniqueness to enforce, this command has nothing to
    check: §18.5 rules "**No unique constraint.** Two guardians may share a
    name and a phone", and §18.10 item 1 withholds every matching rule that
    would let the server decide two rows are the same person. Reuse is the
    operator's decision, taken against the search read before calling this
    at all.

    ``full_name_ar`` is independent of ``full_name`` — P-07 forbids
    transliteration and auto-fill (§18.5). **No ``email``** (R-9), and no
    payer, billing, account, balance or discount field (§18.7)."""

    tenant_id: str
    full_name: str
    full_name_ar: str | None = None
    phone: str | None = None


@dataclass(frozen=True)
class UpdateGuardianCommand(Command):
    """``UpdateGuardian`` (ADR-037 §18.8) — PUT /guardians/{id}.

    Field edits on the three editable columns; ``None`` means "not
    supplied". Permission: ``students.update`` (§18.9).

    There is no ``status`` edge and no delete edge — a guardian has no
    lifecycle (§18.5: no ``status``, no ``is_active``) and §18.10 item 2
    leaves deletion undecided."""

    tenant_id: str
    guardian_id: str
    full_name: str | None = None
    full_name_ar: str | None = None
    phone: str | None = None


@dataclass(frozen=True)
class LinkGuardianToStudentCommand(Command):
    """``LinkGuardianToStudent`` (ADR-037 §18.8) — POST
    /students/{id}/guardians.

    Permission: ``students.update`` — §18.9 gates link and unlink as
    "an **update to the student's guardian set**".

    Both directions are expressed by this one command: a guardian may be
    linked to many students and a student to many guardians (§18.2 ruling
    2). Linking a pair that is already linked with the **same**
    ``relationship`` is a 409 — ``uq_student_guardian_pair`` dual-enforces
    it; with a **different** ``relationship`` it is the in-place correction
    §18.5 authorizes ("a mis-entered ``relationship`` is corrected by
    UPDATE"), never a second row.

    ``created_by`` is the ambient identity, capture-only and empty-safe."""

    tenant_id: str
    student_id: str
    guardian_id: str
    relationship: GuardianRelationship
    created_by: str | None = None


@dataclass(frozen=True)
class UnlinkGuardianFromStudentCommand(Command):
    """``UnlinkGuardianFromStudent`` (ADR-037 §18.8) — DELETE
    /students/{student_id}/guardians/{guardian_id}.

    Permission: ``students.update`` — deliberately **not** a delete code
    (§18.9: "R-1's rejection of ``students.delete`` is not reopened").

    The link row is physically deleted — §18.5's single authorized physical
    delete — and **the ``guardians`` row is retained** (§18.10 item 2: no
    ``DELETE`` on ``guardians``, no cascade, no orphan cleanup). The pair
    identifies the link, so no link id is needed in the URL."""

    tenant_id: str
    student_id: str
    guardian_id: str