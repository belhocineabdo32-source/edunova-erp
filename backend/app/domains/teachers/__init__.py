"""Teachers domain package (ADR-041).

Teacher BC — the production-aligned ``Teacher`` aggregate, 1:1 with the
live ``teachers`` catalog table (zero translation, D1 — storage-is-the-
contract; ADR-041 §12). Ratified lifecycle (RT-1…RT-6) = ``is_active``
boolean only (no invented status machine, no enum — RT-8): soft-terminal
deactivation replaces delete (RT-1 — DELETE un-routed -> 405,
``teachers.delete`` removed from the seed); deactivation/reactivation
COORDINATE the existing Identity machinery (DeactivateUserCommand /
``User.reactivate()`` — RT-2/RT-5) at the application layer, never here
(single-writer discipline — RT-6). ``is_active`` is the authoritative
reporting source; ``users.is_active`` retired from reporting. 4 events v1
(TeacherCreated / TeacherUpdated / TeacherDeactivated / TeacherReactivated
— ``tenant_id`` mandatory, post-commit only, catalog-only: zero
subscribers today, classes precedent ADR-039 §7).

``user_id`` is the legacy ``users`` anchor FK — the IDENTITY/LEGACY
ANCHOR retained verbatim (RT-4; zero retirement in this implementation).
``email`` is the Identity-owned business mirror (uniqueness stays
Identity's authority — RT-6; immutable via the API).

Unsupported vocabulary is intentionally absent (ADR-041 §14): no salary
policy/ledger, no scheduling/workflow links, no Universal Person, no
teaching-advisor — zero production evidence; Finance (ADR-040) and
GroupPriceSet remain non-goals.
"""

from app.domains.teachers.identifiers import TeacherId

__all__ = ["TeacherId"]
