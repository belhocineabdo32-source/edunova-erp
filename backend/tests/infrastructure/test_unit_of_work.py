"""ACT-22 atomicity repair — the two unit-of-work boundaries, side by side.

The Admission -> Enrollment handoff composes two application handlers over one
request-scoped ``Session``, and both of them end with ``commit()``. Which
``UnitOfWork`` each one holds is therefore the whole of the transaction
boundary, and these tests pin it: ``SessionUnitOfWork`` commits, and
``CallerCommittedUnitOfWork`` flushes and leaves the commit to the caller.

The last two tests are the composed shape in miniature — the commit count the
repair is about (one, not two) and the proof that an inner rollback really
discards the inner write rather than merely declining to keep it.
"""

from __future__ import annotations

import pytest
from sqlalchemy import String, create_engine, event, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.infrastructure.persistence.unit_of_work import (
    CallerCommittedUnitOfWork,
    SessionUnitOfWork,
)


class _Base(DeclarativeBase):
    pass


class _Probe(_Base):
    """A row with no business meaning: the boundary is what is under test."""

    __tablename__ = "uow_probe"

    id: Mapped[str] = mapped_column(String, primary_key=True)


@pytest.fixture
def engine(tmp_path):
    """A file database, deliberately not ``:memory:``.

    Proving "not committed" needs a second connection, and SQLite's in-memory
    pool would hand it the writer's own connection — where uncommitted work is
    visible and the test would prove nothing.
    """
    engine = create_engine(f"sqlite:///{tmp_path / 'uow.db'}")
    _Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


def _committed(engine) -> list[str]:
    """What another connection can see — that is, what is actually committed."""
    with engine.connect() as conn:
        return sorted(
            row[0] for row in conn.execute(text("SELECT id FROM uow_probe"))
        )


def _in_transaction(session) -> list[str]:
    """What the caller's own open transaction can see, read through its
    connection so a pending ORM object cannot be mistaken for a flushed one."""
    return sorted(
        row[0]
        for row in session.connection().execute(text("SELECT id FROM uow_probe"))
    )


class TestCallerCommittedUnitOfWork:
    """``commit()`` means flush here — the caller owns the commit."""

    def test_commit_flushes_the_write_into_the_callers_transaction(self, session):
        session.add(_Probe(id="p1"))

        CallerCommittedUnitOfWork(session).commit()

        # Flushed: nothing is pending any more and the INSERT has run, so the
        # caller's later reads in this transaction see it — which is what the
        # Admission handler's probes over the new row depend on.
        assert not session.new
        assert _in_transaction(session) == ["p1"]

    def test_commit_does_not_commit(self, engine, session):
        session.add(_Probe(id="p1"))

        CallerCommittedUnitOfWork(session).commit()

        # No COMMIT was issued, so the row does not exist for anyone else.
        assert _committed(engine) == []

    def test_rollback_discards_the_callers_transaction(self, engine, session):
        uow = CallerCommittedUnitOfWork(session)
        session.add(_Probe(id="p1"))
        uow.commit()

        uow.rollback()

        # Gone from the caller's transaction and never committed: an inner
        # handler that abandons its work abandons the composed operation.
        assert _committed(engine) == []
        assert session.scalars(select(_Probe.id)).all() == []

    def test_flush_is_the_same_write_under_its_own_name(self, engine, session):
        session.add(_Probe(id="p1"))

        CallerCommittedUnitOfWork(session).flush()

        assert _in_transaction(session) == ["p1"]
        assert _committed(engine) == []


class TestSessionUnitOfWork:
    """The route boundary, unchanged — ``POST /enrollments`` still commits."""

    def test_commit_commits(self, engine, session):
        session.add(_Probe(id="p1"))

        SessionUnitOfWork(session).commit()

        assert _committed(engine) == ["p1"]


class TestTheComposedBoundary:
    """The ACT-22 shape in miniature: two handlers, one ``Session``."""

    def test_two_handlers_produce_exactly_one_commit(self, engine, session):
        """The count the repair is about.

        The inner handler's ``commit()`` is a flush, so the outer one issues the
        only COMMIT — and that COMMIT carries both writes, which is what makes
        the handoff atomic rather than merely ordered. With
        ``SessionUnitOfWork`` on both sides this block would commit twice, and
        the window between the two is the one being closed."""
        commits: list[object] = []
        event.listen(session, "after_commit", commits.append)
        inner = CallerCommittedUnitOfWork(session)
        outer = SessionUnitOfWork(session)

        session.add(_Probe(id="inner"))
        inner.commit()
        assert commits == []
        assert _committed(engine) == []

        session.add(_Probe(id="outer"))
        outer.commit()

        assert len(commits) == 1
        assert _committed(engine) == ["inner", "outer"]

    def test_an_inner_rollback_really_discards_the_inner_write(
        self, engine, session
    ):
        """``rollback()`` is not a no-op the caller's commit would undo anyway:
        after it, a later commit by the caller carries only the caller's own
        work. This is the property ``_abandon`` relies on."""
        inner = CallerCommittedUnitOfWork(session)
        session.add(_Probe(id="inner"))
        inner.commit()

        inner.rollback()

        session.add(_Probe(id="outer"))
        SessionUnitOfWork(session).commit()
        assert _committed(engine) == ["outer"]
