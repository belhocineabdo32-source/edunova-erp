"""ADR-045 T0 — Document Storage abstraction (Q14/TQ8).

Minimum contract: store a generated document artifact, retrieve it, test
existence — with immutable final-artifact semantics (no overwrite), tenant
scope, and SHA-256/MIME/size metadata. The initial implementation is the
filesystem adapter (Docker-volume-first); S3 is explicitly out of scope.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.domains.document_engine.value_objects import StorageKey


@dataclass(frozen=True)
class StoredArtifact:
    storage_key: StorageKey
    sha256: str
    size: int
    mime: str


class DocumentStorage(ABC):
    """Tenant-scoped artifact storage. Implementations must never accept
    user-controlled filesystem paths — only validated StorageKey values."""

    @abstractmethod
    def store(
        self,
        *,
        tenant_id: str,
        storage_key: StorageKey,
        content: bytes,
        mime: str,
    ) -> StoredArtifact: ...

    @abstractmethod
    def retrieve(self, tenant_id: str, storage_key: StorageKey) -> bytes | None:
        """Return the artifact bytes, or None if it does not exist."""

    @abstractmethod
    def exists(self, tenant_id: str, storage_key: StorageKey) -> bool: ...
