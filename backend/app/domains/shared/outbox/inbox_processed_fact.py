"""InboxProcessedFact — consumer idempotency foundation.

I-001 / TD-009: Idempotent consumer receives Fact F123, F123, F123
and produces only ONE business consequence.

The processed fact record tracks which events have been consumed.
Duplicate facts are silently ignored. Corrections (new authoritative
state) carry different event_id and are processed as new facts.

Invariant:
    FACT ID + CONSUMER ID = unique constraint
    Duplicate delivery → no duplicate consequence
    Correction → new event_id → processed as new fact
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True, kw_only=True)
class InboxProcessedFact:
    """Immutable record that a specific consumer has processed a specific event."""

    event_id: str
    consumer_id: str
    tenant_id: str
    event_type: str
    processed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
