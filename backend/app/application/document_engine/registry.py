"""ADR-045 T0/TQ2 — in-process typed retrieval service registry.

Maps a retrieval reference (the name stored on a DataSourceDefinition)
to a code-registered typed retrieval callable. This is the ONLY execution
path for data retrieval — there is no SQL text, no ORM expression, and no
arbitrary Python anywhere in the catalog or registry (Q15).
"""

from __future__ import annotations

from typing import Any, Protocol

from app.domains.document_engine.exceptions import DataSourceNotFoundError


class TypedRetrievalService(Protocol):
    def __call__(self, tenant_id: str, **parameters: Any) -> dict[str, Any]: ...


class DataSourceRegistry:
    """Process-wide registry of typed retrieval services. Registrations
    happen in code (future phases register domain-owned services)."""

    def __init__(self) -> None:
        self._services: dict[str, TypedRetrievalService] = {}

    def register(self, retrieval_ref: str, service: TypedRetrievalService) -> None:
        if not retrieval_ref:
            raise ValueError("retrieval_ref must not be empty")
        if retrieval_ref in self._services:
            raise ValueError(
                f"Retrieval service {retrieval_ref!r} is already registered"
            )
        self._services[retrieval_ref] = service

    def resolve(self, retrieval_ref: str) -> TypedRetrievalService:
        service = self._services.get(retrieval_ref)
        if service is None:
            raise DataSourceNotFoundError(
                f"No typed retrieval service registered for {retrieval_ref!r}"
            )
        return service

    def is_registered(self, retrieval_ref: str) -> bool:
        return retrieval_ref in self._services
