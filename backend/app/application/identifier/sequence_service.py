"""Identifier generation (RATIFIED formats and scopes).

* Student: ``STU-YYYY-NNNNNN`` — scope (tenant, calendar year).
* Enrollment: ``ENR-YYYY-NNNNNN`` — scope (tenant, calendar year).
* Group: ``<SUBJECT>-<SEGMENT>-<LEVEL>-G<NN>`` (e.g. ``EN-K-L2-G02``) —
  scope (tenant, subject, educational segment, language level).

The subject token is the RATIFIED canonical ``Subject.token`` (e.g.
English -> ``EN``) — it is used verbatim and is NEVER derived from
``subject.code`` / ``subject.name``. A Subject without a canonical token
(NULL) blocks Group operational-code generation (explicit failure). The
level token is derived from the existing configured ``level.code``
(sanitized). The segment is the RATIFIED canonical set ``K/T/S/GA``.
``MAX+1`` is never used — every number comes from the atomic counter.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime

from app.infrastructure.persistence.identifier.identifier_sequence_repository import (
    IdentifierSequenceRepository,
)

_PREFIX = re.compile(r"[^A-Z0-9]+")
_GROUP_SEQUENCE_YEAR = 0  # group scope has no year component (RATIFIED)


def sanitize_token(code: str | None, max_len: int = 4) -> str:
    """Uppercase alphanumeric token derived from an existing configured
    code (level.code); purely mechanical, not an invented abbreviation
    table."""
    if not code:
        return "X"
    token = _PREFIX.sub("", code.upper())
    return token[:max_len] if token else "X"


class IdentifierSequenceService:
    def __init__(self, repository: IdentifierSequenceRepository) -> None:
        self._repository = repository

    def next_student_code(self, tenant_id: str, year: int | None = None) -> str:
        y = year or datetime.now(UTC).year
        value = self._repository.next_value(tenant_id, "student", y)
        return f"STU-{y}-{value:06d}"

    def next_enrollment_number(self, tenant_id: str, year: int | None = None) -> str:
        y = year or datetime.now(UTC).year
        value = self._repository.next_value(tenant_id, "enrollment", y)
        return f"ENR-{y}-{value:06d}"

    def next_group_code(
        self,
        tenant_id: str,
        subject_id: str,
        subject_token: str | None,
        segment: str,
        level_id: str,
        level_code: str | None,
    ) -> str:
        # RATIFIED: the Group-code subject segment is the canonical
        # Subject.token, used verbatim — an unresolved Subject (token None)
        # must fail explicitly rather than fall back to subject.code/name.
        if not subject_token:
            raise ValueError(
                "Subject has no canonical token — operational group code "
                "cannot be generated"
            )
        scope_key = f"{subject_id}:{segment}:{level_id}"
        value = self._repository.next_value(
            tenant_id, "group", _GROUP_SEQUENCE_YEAR, scope_key
        )
        level_token = sanitize_token(level_code, max_len=6)
        return f"{subject_token}-{segment}-{level_token}-G{value:02d}"
