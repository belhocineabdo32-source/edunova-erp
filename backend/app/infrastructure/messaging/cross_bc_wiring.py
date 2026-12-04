"""Cross-BC event wiring — I-002 Finance → Enrollment, I-003 Attendance → Enrollment.

Registers cross-BC consumers with the CrossBCEventRouter. This module
is the single place where cross-BC event routing is configured.

Architecture:
    OutboxProcessor → CrossBCEventRouter → Consumer (own transaction)

The router is configured once at application startup. The OutboxProcessor
uses it to route outbox entries to the appropriate BC consumers.

Invariant:
    Each consumer runs in its own DB session/transaction
    No distributed transactions
    No cross-BC direct invocation from producers
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.application.enrollment.attendance_fact_consumer import (
    create_attendance_consumer,
)
from app.application.enrollment.payment_recorded_consumer import (
    create_enrollment_consumer,
)
from app.infrastructure.messaging.cross_bc_event_router import CrossBCEventRouter


def configure_cross_bc_router() -> CrossBCEventRouter:
    """Configure the cross-BC event router with all registered consumers.

    Returns a configured CrossBCEventRouter ready for use by
    OutboxProcessor.

    I-002: registers PaymentRecorded → enrollment consumer.
    I-003: registers AttendanceRecorded → attendance consumer.
    Future integrations add their consumers here.
    """
    router = CrossBCEventRouter()

    # I-002: PaymentRecorded → Enrollment BC
    # Consumer creates LessonEntitlement in its own transaction.
    router.register("PaymentRecorded", create_enrollment_consumer)

    # I-003: AttendanceRecorded → Enrollment BC
    # Consumer reconciles LessonEntitlement via AttendanceConsequence.
    router.register("AttendanceRecorded", create_attendance_consumer)

    return router


def create_session_factory(
    engine: Any,
) -> Callable[..., Any]:
    """Create a session factory for the cross-BC router.

    The session factory creates new DB sessions for consumer
    invocations, ensuring transactional isolation between BCs.
    """
    from sqlalchemy.orm import sessionmaker

    return sessionmaker(bind=engine)  # type: ignore[arg-type]
