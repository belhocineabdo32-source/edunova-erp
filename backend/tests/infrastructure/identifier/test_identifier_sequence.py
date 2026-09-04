"""RATIFIED atomic identifier-sequence repository tests.

Verifies the concurrency-safe allocation mechanism on SQLite (the
production path is PostgreSQL; the repository uses the dialect-aware
``INSERT … ON CONFLICT DO UPDATE SET current_value = current_value + 1 …
RETURNING`` — both dialects share identical semantics).
"""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.infrastructure.persistence.identifier.identifier_sequence_repository import (
    IdentifierSequenceRepository,
)


@pytest.fixture
def session() -> Session:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        yield db


def test_allocations_are_distinct(session: Session) -> None:
    repo = IdentifierSequenceRepository(session)
    a = repo.next_value("t1", "student", 2026)
    b = repo.next_value("t1", "student", 2026)
    assert a == 1
    assert b == 2


def test_tenant_isolation(session: Session) -> None:
    repo = IdentifierSequenceRepository(session)
    assert repo.next_value("t1", "student", 2026) == 1
    assert repo.next_value("t1", "student", 2026) == 2
    assert repo.next_value("t2", "student", 2026) == 1  # independent


def test_year_isolation(session: Session) -> None:
    repo = IdentifierSequenceRepository(session)
    assert repo.next_value("t1", "enrollment", 2026) == 1
    assert repo.next_value("t1", "enrollment", 2027) == 1


def test_group_scope_key_isolation(session: Session) -> None:
    repo = IdentifierSequenceRepository(session)
    assert repo.next_value("t1", "group", 0, "sub-a:K:lvl-a") == 1
    assert repo.next_value("t1", "group", 0, "sub-a:K:lvl-a") == 2
    assert repo.next_value("t1", "group", 0, "sub-a:T:lvl-a") == 1  # other segment
    assert repo.next_value("t1", "group", 0, "sub-b:K:lvl-a") == 1  # other subject


def test_unknown_kind_rejected(session: Session) -> None:
    repo = IdentifierSequenceRepository(session)
    with pytest.raises(ValueError):
        repo.next_value("t1", "invoice", 2026)
