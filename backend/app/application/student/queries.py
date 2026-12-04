from __future__ import annotations

from dataclasses import dataclass

from app.application.query import Query


@dataclass(frozen=True)
class ListStudentsQuery(Query):
    """Ratified query (ADR-037 §5) — GET /students.

    Tenant-scoped list ordered ``created_at`` desc."""

    tenant_id: str


@dataclass(frozen=True)
class SearchStudentsQuery(Query):
    """CAP-01 — ``GET /students`` (with or without ``?q``), resolved in SQL.

    ``term is None`` is the unfiltered page, so this one query serves the
    plain list read and the search read alike; a term is a case-insensitive
    contains-match over ``first_name``, ``last_name``, ``first_name_ar``,
    ``last_name_ar``, ``student_code``, ``phone`` and ``email``.

    ``limit``/``offset`` reach the database as ``LIMIT``/``OFFSET`` — this
    query does not describe a Python slice. **Several rows are a valid
    answer**: no ranking, no relevance score, no normalisation, no fuzzy
    matching, no de-duplication and no merge (the ADR-037 §18.10 item 1
    restraint carried over from guardian search). ``tenant_id`` is the
    authenticated tenant (ADR-027) — never a client input."""

    tenant_id: str
    term: str | None = None
    limit: int = 20
    offset: int = 0


@dataclass(frozen=True)
class GetStudentByIdQuery(Query):
    """Ratified query (ADR-037 §5) — GET /students/{id}.

    Tenant ownership probe happens at the API layer (403) and in the
    handler (404 parity)."""

    tenant_id: str
    student_id: str


# --------------------------------------------------------------------------
# ACT-26 — guardian reads. All gated by ``students.view`` (ADR-037 §18.9 —
# zero new permission codes; a ``guardians.*`` family is forbidden by §18.8).
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class GetGuardianByIdQuery(Query):
    """GET /guardians/{id}. Tenant ownership probe at the API layer (403,
    ID-008A) and in the handler (404 parity)."""

    tenant_id: str
    guardian_id: str


@dataclass(frozen=True)
class ListGuardiansQuery(Query):
    """GET /guardians (no ``q``) — browse the tenant's guardians (§4.3).

    The unfiltered read of ``GuardianRepository.list_by_tenant`` in the
    Students limit/offset convention (ADR-043): newest first, one SQL page,
    no pagination metadata, no counts — the operator browses and opens a
    guardian for detail (§18.5 — a guardian is reusable across students,
    never merged or auto-linked here)."""

    tenant_id: str
    limit: int = 20
    offset: int = 0


@dataclass(frozen=True)
class SearchGuardiansQuery(Query):
    """GET /guardians?q=… — the search-and-reuse read (§4.3 capability row).

    **§18.10 item 1: this read "may legitimately return several rows".** It
    is not a dedup probe and must never become one — no normalisation, no
    fuzzy matching, no ranking, no "same person" verdict. The operator reads
    the list and selects; ACT-27 field 11's reuse test proves reuse of a
    guardian *the operator selected*."""

    tenant_id: str
    term: str
    limit: int = 50


@dataclass(frozen=True)
class ListStudentGuardiansQuery(Query):
    """GET /students/{id}/guardians — one direction of §18.2 ruling 2."""

    tenant_id: str
    student_id: str


@dataclass(frozen=True)
class ListGuardianStudentsQuery(Query):
    """GET /guardians/{id}/students — the other direction, the one a
    ``parent_id`` column could not have expressed (§18.6)."""

    tenant_id: str
    guardian_id: str


@dataclass(frozen=True)
class ListSiblingsQuery(Query):
    """GET /students/{id}/siblings — **the derivation of §18.6**.

    "A read over ``student_guardians`` — the students sharing a
    ``guardian_id`` within the tenant. No ``Sibling`` entity, no
    ``siblings`` table, no ``family_id``, no stored count, no cached
    sibling list." Answers with the sibling students themselves, computed
    on every call, and nothing financial follows from the answer (§18.7)."""

    tenant_id: str
    student_id: str