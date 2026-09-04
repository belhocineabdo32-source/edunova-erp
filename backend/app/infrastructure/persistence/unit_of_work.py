from __future__ import annotations

from sqlalchemy.orm import Session

from app.application.unit_of_work import UnitOfWork


class SessionUnitOfWork(UnitOfWork):
    def __init__(self, session: Session) -> None:
        self._session = session

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    def flush(self) -> None:
        self._session.flush()

    @property
    def session(self) -> Session:
        return self._session


class CallerCommittedUnitOfWork(UnitOfWork):
    """The unit of work for a handler running inside another's transaction.

    ``commit()`` **flushes**; the real commit belongs to whoever opened the
    transaction. It is the same ``Session``, so writes made through this
    boundary are visible to the caller's later reads in that transaction and
    they land — or vanish — with the caller's single commit.

    **Why this exists.** ACT-22's Admission -> Enrollment handoff composes
    two application handlers over one request-scoped ``Session``: the
    Enrollment BC creates the enrollment, then Admission transitions the
    request that asked for it. Both handlers are written against
    ``UnitOfWork`` and both end with ``commit()``. With ``SessionUnitOfWork``
    on both sides that is two commits, and a failure between them leaves a
    committed enrollment whose admission request was never linked to it —
    the orphan mirror of the dead ``ENROLLED`` that ADR-033 R-3 forbids.
    Handing the inner handler this boundary instead closes the window
    without touching the inner handler: the enrollment insert, the admission
    transition, the status-history row and the ``enrollment_id`` linkage
    become one commit.

    **Why not change the inner handler.** ``CreateEnrollmentHandler`` is the
    certified command behind ``POST /enrollments`` and must keep committing
    when it is the outermost caller, which is every other way it is reached.
    The composition, not the command, is what differs — so the composition
    supplies the boundary.

    **The contract, stated so it cannot be misread.** Valid *only* when the
    caller owns an open transaction and will commit or roll it back itself,
    and only through that caller's own ``Session``. ``rollback()`` really
    does roll the caller's transaction back: an inner handler that abandons
    its work abandons the whole composed operation, which is the point of
    composing them.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def commit(self) -> None:
        """Flush, do not commit — the caller commits."""
        self._session.flush()

    def rollback(self) -> None:
        self._session.rollback()

    def flush(self) -> None:
        self._session.flush()
