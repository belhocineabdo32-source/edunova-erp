"""ADR-045 T0 — filesystem storage abstraction tests (immutability,
SHA-256/MIME/size, tenant scope, path-traversal rejection)."""

from __future__ import annotations

import hashlib

import pytest

from app.domains.document_engine.exceptions import ArtifactAlreadyExistsError
from app.domains.document_engine.value_objects import StorageKey
from app.infrastructure.storage import FilesystemDocumentStorage


@pytest.fixture
def storage(tmp_path):
    return FilesystemDocumentStorage(str(tmp_path / "documents"))


def _key(tenant="tenant-a", doc_id="doc-1"):
    return StorageKey(tenant, 2026, "official_document", doc_id)


class TestStoreRetrieve:
    def test_store_and_retrieve_roundtrip(self, storage) -> None:
        content = b"%PDF-1.4 test artifact"
        artifact = storage.store(
            tenant_id="tenant-a",
            storage_key=_key(),
            content=content,
            mime="application/pdf",
        )
        assert artifact.sha256 == hashlib.sha256(content).hexdigest()
        assert artifact.size == len(content)
        assert artifact.mime == "application/pdf"
        assert storage.exists("tenant-a", _key()) is True
        assert storage.retrieve("tenant-a", _key()) == content

    def test_retrieve_missing_returns_none(self, storage) -> None:
        assert storage.retrieve("tenant-a", _key(doc_id="missing")) is None
        assert storage.exists("tenant-a", _key(doc_id="missing")) is False

    def test_immutable_no_overwrite(self, storage) -> None:
        storage.store(
            tenant_id="tenant-a", storage_key=_key(),
            content=b"v1", mime="application/pdf",
        )
        with pytest.raises(ArtifactAlreadyExistsError):
            storage.store(
                tenant_id="tenant-a", storage_key=_key(),
                content=b"v2", mime="application/pdf",
            )
        # original bytes unchanged
        assert storage.retrieve("tenant-a", _key()) == b"v1"

    def test_tenant_isolation_by_directory(self, storage) -> None:
        key_a = StorageKey("tenant-a", 2026, "official_document", "doc-1")
        key_b = StorageKey("tenant-b", 2026, "official_document", "doc-1")
        storage.store(
            tenant_id="tenant-a", storage_key=key_a,
            content=b"AAA", mime="application/pdf",
        )
        storage.store(
            tenant_id="tenant-b", storage_key=key_b,
            content=b"BBB", mime="application/pdf",
        )
        assert storage.retrieve("tenant-a", key_a) == b"AAA"
        assert storage.retrieve("tenant-b", key_b) == b"BBB"
        # cross-tenant access to another tenant's key is refused outright
        with pytest.raises(ValueError):
            storage.exists("tenant-a", key_b)
        with pytest.raises(ValueError):
            storage.retrieve("tenant-b", key_a)

    def test_tenant_scope_mismatch_rejected(self, storage) -> None:
        with pytest.raises(ValueError):
            storage.store(
                tenant_id="tenant-b",
                storage_key=_key(tenant="tenant-a"),
                content=b"x", mime="application/pdf",
            )
        with pytest.raises(ValueError):
            storage.retrieve("tenant-b", _key(tenant="tenant-a"))

    def test_path_traversal_rejected(self, storage, tmp_path) -> None:
        with pytest.raises(ValueError):
            storage.store(
                tenant_id="tenant-a",
                storage_key=StorageKey("tenant-a", 2026, "official_document", "../etc"),
                content=b"x", mime="application/pdf",
            )
        # nothing was written outside the base directory
        assert not (tmp_path / "etc").exists()
