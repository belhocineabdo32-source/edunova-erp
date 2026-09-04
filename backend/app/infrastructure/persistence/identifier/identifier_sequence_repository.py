"""Atomic identifier-sequence repository (RATIFIED concurrency mechanism).

Allocation is a single atomic upsert that is safe under concurrent
requests on BOTH PostgreSQL and SQLite (>= 3.35):

    INSERT … ON CONFLICT (tenant, kind, year, scope) DO UPDATE
        SET current_value = current_value + 1
    RETURNING current_value

No ``MAX(existing)+1`` and no unsafe read-modify-write is ever used.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy.orm import Session

from app.infrastructure.persistence.identifier.identifier_sequences_table import (
    identifier_sequences_table,
)

SEQUENCE_KINDS = {"student", "enrollment", "group"}


class IdentifierSequenceRepository:
    """Grants the next integer in a (tenant, kind, year, scope) unit."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def next_value(
        self,
        tenant_id: str,
        sequence_kind: str,
        year: int,
        scope_key: str = "",
    ) -> int:
        if sequence_kind not in SEQUENCE_KINDS:
            raise ValueError(
                f"Unknown identifier sequence kind: {sequence_kind!r}"
            )
        dialect = self._session.get_bind().dialect.name
        if dialect == "postgresql":
            from sqlalchemy.dialects.postgresql import insert as pg_insert

            ins: Any = pg_insert(identifier_sequences_table)
        else:
            from sqlalchemy.dialects.sqlite import insert as sqlite_insert

            ins = sqlite_insert(identifier_sequences_table)

        stmt = (
            ins.values(
                id=str(uuid4()),
                tenant_id=tenant_id,
                sequence_kind=sequence_kind,
                year=year,
                scope_key=scope_key,
                current_value=1,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )
            .on_conflict_do_update(
                index_elements=[
                    "tenant_id",
                    "sequence_kind",
                    "year",
                    "scope_key",
                ],
                set_={
                    "current_value": identifier_sequences_table.c.current_value + 1,
                    "updated_at": datetime.now(timezone.utc),
                },
            )
            .returning(identifier_sequences_table.c.current_value)
        )
        result = self._session.execute(stmt)
        return int(result.scalar_one())
