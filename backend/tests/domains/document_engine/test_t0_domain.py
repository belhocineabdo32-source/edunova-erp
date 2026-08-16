"""ADR-045 T0 — domain tests for the Document Engine foundations
(value objects + entities)."""

from __future__ import annotations

import json

import pytest

from app.domains.document_engine.entities.data_source_definition import (
    DataSourceDefinition,
)
from app.domains.document_engine.entities.document_metadata import (
    DocumentMetadata,
)
from app.domains.document_engine.entities.generation_request import (
    COMPLETED,
    FAILED,
    PENDING,
    GenerationRequest,
)
from app.domains.document_engine.exceptions import (
    InvalidDataSourceDefinitionError,
    InvalidGenerationStateError,
)
from app.domains.document_engine.value_objects import (
    IdempotencyKey,
    Sha256Hex,
    StorageKey,
)


class TestStorageKey:
    def test_value_and_parse_roundtrip(self) -> None:
        key = StorageKey("tenant-a", 2026, "official_document", "doc-1")
        assert key.value == "tenant-a/2026/official_document/doc-1"
        assert StorageKey.parse(key.value) == key

    def test_rejects_path_traversal(self) -> None:
        with pytest.raises(ValueError):
            StorageKey("tenant-a", 2026, "official_document", "..")
        with pytest.raises(ValueError):
            StorageKey("tenant-a", 2026, "official_document", "../etc")
        with pytest.raises(ValueError):
            StorageKey("tenant-a", 2026, "official_document", "a/b")
        with pytest.raises(ValueError):
            StorageKey("tenant/a", 2026, "official_document", "doc")

    def test_rejects_invalid_segments(self) -> None:
        with pytest.raises(ValueError):
            StorageKey("tenant-a", 2026, "bad type!", "doc")
        with pytest.raises(ValueError):
            StorageKey("tenant-a", 26, "official_document", "doc")
        with pytest.raises(ValueError):
            StorageKey("tenant-a", 2026, "official_document", "")

    def test_parse_rejects_wrong_segment_count(self) -> None:
        with pytest.raises(ValueError):
            StorageKey.parse("a/b/c")
        with pytest.raises(ValueError):
            StorageKey.parse("a/b/c/d/e")


class TestHashes:
    def test_sha256_validation(self) -> None:
        assert Sha256Hex("a" * 64).value == "a" * 64
        with pytest.raises(ValueError):
            Sha256Hex("a" * 63)
        with pytest.raises(ValueError):
            Sha256Hex("g" * 64)

    def test_idempotency_key_validation(self) -> None:
        assert IdempotencyKey("k-1").value == "k-1"
        with pytest.raises(ValueError):
            IdempotencyKey("")
        with pytest.raises(ValueError):
            IdempotencyKey("x" * 201)


class TestDocumentMetadata:
    def test_create_with_required_metadata(self) -> None:
        m = DocumentMetadata.create(
            tenant_id="tenant-a",
            document_type="official_document",
            storage_key=StorageKey("tenant-a", 2026, "official_document", "doc-1"),
            sha256=Sha256Hex("a" * 64),
            mime="application/pdf",
            size=1024,
        )
        assert m.tenant_id == "tenant-a"
        assert m.storage_key.value == "tenant-a/2026/official_document/doc-1"
        assert m.immutable is True
        assert m.version == 1

    def test_rejects_bad_type_mime_size(self) -> None:
        key = StorageKey("tenant-a", 2026, "official_document", "doc-1")
        with pytest.raises(ValueError):
            DocumentMetadata.create(
                tenant_id="t", document_type="certificate",  # not a category
                storage_key=key, sha256=Sha256Hex("a" * 64),
                mime="application/pdf", size=1,
            )
        with pytest.raises(ValueError):
            DocumentMetadata.create(
                tenant_id="t", document_type="official_document",
                storage_key=key, sha256=Sha256Hex("a" * 64),
                mime="", size=1,
            )
        with pytest.raises(ValueError):
            DocumentMetadata.create(
                tenant_id="t", document_type="official_document",
                storage_key=key, sha256=Sha256Hex("a" * 64),
                mime="application/pdf", size=-1,
            )


class TestDataSourceDefinition:
    def test_create_validates_schema_and_parameters(self) -> None:
        d = DataSourceDefinition.create(
            tenant_id="tenant-a",
            source_code="student_list",
            result_schema={"name": {"type": "str", "required": True}},
            parameters=[{"name": "group_id", "type": "str"}],
            required_capability="report.view",
            retrieval_ref="academic.student_list",
        )
        assert d.source_code == "student_list"
        assert json.loads(d.result_schema)["name"]["type"] == "str"
        assert json.loads(d.parameters)[0]["name"] == "group_id"

    def test_rejects_invalid_schema(self) -> None:
        with pytest.raises(InvalidDataSourceDefinitionError):
            DataSourceDefinition.create(
                tenant_id="t", source_code="bad",
                result_schema={"f": {"type": "python_exec"}},  # unsupported
                parameters=[],
                required_capability="x", retrieval_ref="svc.x",
            )

    def test_rejects_invalid_parameters(self) -> None:
        with pytest.raises(InvalidDataSourceDefinitionError):
            DataSourceDefinition.create(
                tenant_id="t", source_code="bad",
                result_schema={"f": {"type": "str"}},
                parameters=[{"name": "p", "type": "raw_sql"}],
                required_capability="x", retrieval_ref="svc.x",
            )

    def test_has_no_sql_query_or_expression_fields(self) -> None:
        """Q15 safety by construction: the catalog entity carries metadata
        only — there is no SQL/query/expression surface at all."""
        fields = [f.name for f in DataSourceDefinition.__dataclass_fields__.values()]  # type: ignore[attr-defined]
        for forbidden in ("sql", "query", "expression", "exec", "code_exec"):
            assert forbidden not in fields

    def test_lifecycle_toggle(self) -> None:
        d = DataSourceDefinition.create(
            tenant_id="t", source_code="src",
            result_schema={"f": {"type": "str"}}, parameters=[],
            required_capability="x", retrieval_ref="svc.x",
        )
        d.deactivate()
        assert d.is_active is False
        assert d.version == 2
        d.activate()
        assert d.is_active is True


class TestGenerationRequest:
    def _make(self) -> GenerationRequest:
        return GenerationRequest.create(
            tenant_id="tenant-a",
            idempotency_key="gen-1",
            operation_type="document.generate",
        )

    def test_create_starts_pending(self) -> None:
        r = self._make()
        assert r.status == PENDING
        assert r.version == 1

    def test_complete_from_pending(self) -> None:
        r = self._make()
        r.mark_completed("doc-1")
        assert r.status == COMPLETED
        assert r.result_ref == "doc-1"
        assert r.completed_at is not None
        assert r.version == 2

    def test_fail_from_pending(self) -> None:
        r = self._make()
        r.mark_failed()
        assert r.status == FAILED

    def test_retry_from_failed_clears_result(self) -> None:
        r = self._make()
        r.mark_completed("x")
        with pytest.raises(InvalidGenerationStateError):
            r.mark_completed("y")
        f = self._make()
        f.mark_failed()
        f.retry()
        assert f.status == PENDING
        assert f.result_ref is None
        assert f.completed_at is None

    def test_illegal_transitions_rejected(self) -> None:
        r = self._make()
        with pytest.raises(InvalidGenerationStateError):
            r.retry()
        r.mark_completed("d")
        with pytest.raises(InvalidGenerationStateError):
            r.mark_failed()
        with pytest.raises(InvalidGenerationStateError):
            r.retry()
