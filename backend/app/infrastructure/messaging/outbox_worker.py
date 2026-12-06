"""OutboxWorker — scheduled drain for the transactional outbox.

Runs ``OutboxProcessor`` for every tenant that has PENDING entries. This is
the operational process that was missing after I-001/I-002: producers commit
outbox facts, but nothing drained them.

Deferred event types
--------------------
``DEFERRED_EVENT_TYPES`` are skipped and left PENDING on purpose. Both feed
the Enrollment integration that is closed by owner decision until the S6
activation slice is authorized:

* ``PaymentRecorded`` — would create a ``LessonEntitlement`` through
  ``PaymentRecordedConsumer``, whose session-count resolver is still a stub
  returning 8 (a rejected rule). Publishing/routing it now would either
  activate an unapproved business rule or silently discard the fact.
* ``AttendanceRecorded`` — would write ``AttendanceConsequence`` rows and
  consume entitlements that do not exist yet.

The worker therefore registers **no** cross-BC router. Deferred facts stay
visible in ``outbox_status`` (classified as expected backlog) and remain
available for a future, authorized backfill decision.

Everything else is published through the legacy ``EventPublisher`` path and
marked PUBLISHED, so FAILED rows become meaningful and the queue does not
grow silently.

Usage:
    worker = OutboxWorker(session_factory)
    worker.run_once()                 # one drain pass
    worker.run_forever(interval=15)   # daemon loop
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.application.event_publisher import EventPublisher
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.messaging.outbox_processor import OutboxProcessor
from app.infrastructure.persistence.outbox.outbox_repository import (
    SqlAlchemyOutboxEntryRepository,
)
from app.infrastructure.persistence.outbox.outbox_tables import outbox_entries_table

logger = logging.getLogger(__name__)

# Closed by owner decision until the S6 / I-003 entitlement slices are
# authorized. Do not widen without a governance decision.
DEFERRED_EVENT_TYPES: frozenset[str] = frozenset(
    {"PaymentRecorded", "AttendanceRecorded"}
)


@dataclass(frozen=True)
class OutboxRunResult:
    """Summary of one drain pass."""

    tenants: int
    published: int
    failed: int
    deferred_pending: int
    errors: int

    @property
    def healthy(self) -> bool:
        return self.errors == 0 and self.failed == 0


class OutboxWorker:
    """Drains PENDING outbox entries, keeping deferred types untouched."""

    def __init__(
        self,
        session_factory: Callable[[], Session],
        publisher: EventPublisher | None = None,
        deferred_event_types: frozenset[str] = DEFERRED_EVENT_TYPES,
        batch_size: int = 100,
    ) -> None:
        self._session_factory = session_factory
        self._publisher = publisher or InMemoryEventPublisher()
        self._deferred = frozenset(deferred_event_types)
        self._batch_size = batch_size

    def run_once(self) -> OutboxRunResult:
        session = self._session_factory()
        try:
            tenant_ids = self._tenants_with_pending(session)
            published = 0
            errors = 0

            for tenant_id in tenant_ids:
                repository = SqlAlchemyOutboxEntryRepository(session, tenant_id)
                processor = OutboxProcessor(
                    repository,
                    self._publisher,
                    batch_size=self._batch_size,
                )
                try:
                    published += processor.process_batch(
                        tenant_id, exclude_event_types=self._deferred,
                    )
                    session.commit()
                except Exception:
                    session.rollback()
                    errors += 1
                    logger.exception(
                        "Outbox drain failed for tenant %s", tenant_id,
                    )

            failed = self._count(session, "FAILED")
            deferred_pending = self._count_deferred_pending(session)
            result = OutboxRunResult(
                tenants=len(tenant_ids),
                published=published,
                failed=failed,
                deferred_pending=deferred_pending,
                errors=errors,
            )
            logger.info(
                "Outbox drain: tenants=%d published=%d failed=%d "
                "deferred_pending=%d errors=%d",
                result.tenants,
                result.published,
                result.failed,
                result.deferred_pending,
                result.errors,
            )
            return result
        finally:
            session.close()

    def run_forever(
        self,
        interval_seconds: float = 15.0,
        max_loops: int | None = None,
    ) -> None:
        loops = 0
        while max_loops is None or loops < max_loops:
            try:
                self.run_once()
            except Exception:
                logger.exception("Outbox worker pass crashed")
            loops += 1
            if max_loops is not None and loops >= max_loops:
                break
            time.sleep(interval_seconds)

    @staticmethod
    def _tenants_with_pending(session: Session) -> list[str]:
        rows = session.execute(
            select(outbox_entries_table.c.tenant_id)
            .where(outbox_entries_table.c.status == "PENDING")
            .distinct()
            .order_by(outbox_entries_table.c.tenant_id)
        ).scalars()
        return list(rows)

    def _count_deferred_pending(self, session: Session) -> int:
        if not self._deferred:
            return 0
        return (
            session.execute(
                select(func.count())
                .select_from(outbox_entries_table)
                .where(
                    outbox_entries_table.c.status == "PENDING",
                    outbox_entries_table.c.event_type.in_(sorted(self._deferred)),
                )
            ).scalar()
            or 0
        )

    @staticmethod
    def _count(session: Session, status: str) -> int:
        return (
            session.execute(
                select(func.count())
                .select_from(outbox_entries_table)
                .where(outbox_entries_table.c.status == status)
            ).scalar()
            or 0
        )
