"""ADR-045 T0 — Filesystem document storage adapter (Docker-volume-first).

Immutable final-artifact semantics: storing over an existing key is
refused (ArtifactAlreadyExistsError). Paths are derived ONLY from
validated StorageKey segments — never from user-controlled paths; the
base directory is configuration (DOCUMENT_STORAGE_PATH), and every
segment is validated by the StorageKey value object (no separators,
no ``..`` traversal).
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from app.domains.document_engine.exceptions import ArtifactAlreadyExistsError
from app.domains.document_engine.storage import DocumentStorage, StoredArtifact
from app.domains.document_engine.value_objects import StorageKey


class FilesystemDocumentStorage(DocumentStorage):
    def __init__(self, base_path: str) -> None:
        self._base = Path(base_path)

    def _resolve(self, key: StorageKey) -> Path:
        # StorageKey validation guarantees safe relative segments.
        return self._base.joinpath(*key.value.split("/"))

    def store(
        self,
        *,
        tenant_id: str,
        storage_key: StorageKey,
        content: bytes,
        mime: str,
    ) -> StoredArtifact:
        if storage_key.tenant_id != tenant_id:
            raise ValueError("Storage key tenant does not match tenant scope")
        target = self._resolve(storage_key)
        if target.exists():
            raise ArtifactAlreadyExistsError(
                f"Artifact already exists at {storage_key.value} "
                "(immutable final-artifact semantics)"
            )
        target.parent.mkdir(parents=True, exist_ok=True)
        # exclusive create — no overwrite race
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(content)
        except BaseException:
            target.unlink(missing_ok=True)
            raise
        sha256 = hashlib.sha256(content).hexdigest()
        return StoredArtifact(
            storage_key=storage_key,
            sha256=sha256,
            size=len(content),
            mime=mime,
        )

    def retrieve(self, tenant_id: str, storage_key: StorageKey) -> bytes | None:
        if storage_key.tenant_id != tenant_id:
            raise ValueError("Storage key tenant does not match tenant scope")
        target = self._resolve(storage_key)
        if not target.is_file():
            return None
        return target.read_bytes()

    def exists(self, tenant_id: str, storage_key: StorageKey) -> bool:
        if storage_key.tenant_id != tenant_id:
            raise ValueError("Storage key tenant does not match tenant scope")
        return self._resolve(storage_key).is_file()
