from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from app.domains.document_engine.exceptions import (
    InvalidGenerationStateError,
)
from app.domains.document_engine.identifiers import GenerationRequestId
from app.domains.document_engine.value_objects import IdempotencyKey
from app.domains.shared.aggregate_root import AggregateRoot

# ADR-045 T0 — Idempotency foundation for future document generation
# operations (receipt generation, certificate issuance, document
# generation). Generic: no business operation logic lives here — only the
# PENDING → COMPLETED/FAILED request lifecycle, duplicate detection, and
# safe retry (FAILED → new attempt).

PENDING = "PENDING"
COMPLETED = "COMPLETED"
FAILED = "FAILED"
_STATUSES = frozenset({PENDING, COMPLETED, FAILED})


@dataclass(kw_only=True)
class GenerationRequest(AggregateRoot[GenerationRequestId]):
    tenant_id: str
    idempotency_key: IdempotencyKey
    operation_type: str
    status: str = PENDING
    result_ref: str | None = None
    request_ref: str | None = None
    created_at: datetime | None = None
    completed_at: datetime | None = None
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.status not in _STATUSES:
            raise ValueError(f"status must be one of {sorted(_STATUSES)}")
        if not self.operation_type or len(self.operation_type) > 50:
            raise ValueError(
                "operation_type must be non-empty and ≤50 characters"
            )

    @staticmethod
    def create(
        *,
        tenant_id: str,
        idempotency_key: str,
        operation_type: str,
        request_ref: str | None = None,
        request_id: GenerationRequestId | None = None,
    ) -> GenerationRequest:
        return GenerationRequest(
            id=request_id or GenerationRequestId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            idempotency_key=IdempotencyKey(idempotency_key),
            operation_type=operation_type,
            status=PENDING,
            request_ref=request_ref,
        )

    def mark_completed(self, result_ref: str) -> None:
        if self.status != PENDING:
            raise InvalidGenerationStateError(
                f"Cannot complete a generation request in state {self.status}"
            )
        self.status = COMPLETED
        self.result_ref = result_ref
        self.completed_at = datetime.now()
        self._increment_version()

    def mark_failed(self) -> None:
        if self.status != PENDING:
            raise InvalidGenerationStateError(
                f"Cannot fail a generation request in state {self.status}"
            )
        self.status = FAILED
        self.completed_at = datetime.now()
        self._increment_version()

    def retry(self) -> None:
        """FAILED → PENDING (new attempt) — safe retry semantics."""
        if self.status != FAILED:
            raise InvalidGenerationStateError(
                f"Cannot retry a generation request in state {self.status}"
            )
        self.status = PENDING
        self.completed_at = None
        self.result_ref = None
        self._increment_version()
