"""InboxProcessor — I-001 foundation.

Provides the technical boundary for idempotent consumer processing.
The consumer must safely receive:
    Fact F123, Fact F123, Fact F123
without producing three business consequences.

Design:
- Before processing: check if (event_id, consumer_id) exists in inbox
- If exists: skip (duplicate delivery)
- If not exists: process AND record in inbox atomically
- Processing state and business consequence share the same transaction

The processor does NOT implement business rules.
It provides the generic idempotency foundation that later consumers
(Finance → Enrollment, Attendance → Enrollment) will use.

Corrections are NOT duplicates:
- A correction carries a DIFFERENT event_id
- A correction is processed as a new fact
- The correction's event_id is recorded as a new inbox entry
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.domains.shared.outbox.inbox_processed_fact import InboxProcessedFact
from app.domains.shared.outbox.inbox_repository import InboxProcessedFactRepository

logger = logging.getLogger(__name__)


@dataclass(frozen=True, kw_only=True)
class IncomingFact:
    """Generic incoming fact for consumer processing.

    Carries the event identity and payload.
    The consumer handler provides the business consequence logic.
    """
    event_id: str
    event_type: str
    tenant_id: str
    payload: dict[str, Any]


class InboxProcessor:
    """Provides idempotent consumer processing foundation.

    Usage:
        processor = InboxProcessor(inbox_repo, consumer_handler)
        result = processor.process(incoming_fact, tenant_id="school-1")

    The consumer_handler is a callable that receives the fact and
    returns True if processing succeeded, False otherwise.
    The handler MUST be called within the same transaction as the
    inbox record to ensure atomicity.
    """

    def __init__(
        self,
        inbox_repository: InboxProcessedFactRepository,
        consumer_id: str,
    ) -> None:
        self._inbox = inbox_repository
        self._consumer_id = consumer_id

    def is_duplicate(self, fact: IncomingFact) -> bool:
        """Check if this fact has already been processed by this consumer."""
        return self._inbox.is_processed(
            event_id=fact.event_id,
            consumer_id=self._consumer_id,
            tenant_id=fact.tenant_id,
        )

    def record_processed(self, fact: IncomingFact) -> None:
        """Record that this fact has been processed.

        MUST be called within the same transaction as the business consequence.
        """
        processed = InboxProcessedFact(
            event_id=fact.event_id,
            consumer_id=self._consumer_id,
            tenant_id=fact.tenant_id,
            event_type=fact.event_type,
        )
        self._inbox.record_processed(processed)

    def process_atomically(
        self,
        fact: IncomingFact,
        business_handler: Callable[[IncomingFact], None],
    ) -> bool:
        """Process a fact idempotently.

        1. Check if already processed → skip if duplicate
        2. Execute business_handler (which must be in the same transaction)
        3. Record as processed (same transaction)

        Returns True if the fact was processed, False if skipped (duplicate).
        """
        if self.is_duplicate(fact):
            logger.debug(
                "Skipping duplicate fact %s for consumer %s",
                fact.event_id,
                self._consumer_id,
            )
            return False

        # Execute business consequence (must be in same transaction)
        business_handler(fact)

        # Record as processed (same transaction)
        self.record_processed(fact)

        return True
