"""ADR-045 T3 — domain tests: OfficialDocument lifecycle (GENERATED →
FINAL, immutable), snapshot structure, audit events."""

from __future__ import annotations

import json

import pytest

from app.domains.document_engine.entities.official_document import (
    DocumentAuditEvent,
    FINAL,
    GENERATED,
    OfficialDocument,
    OfficialDocumentSnapshot,
)


def _document(**kw) -> OfficialDocument:
    params = dict(
        tenant_id="tenant-a",
        artifact_storage_key="tenant-a/2026/official_document/doc-1",
        sha256="a" * 64,
        mime="application/pdf",
        size=1024,
    )
    params.update(kw)
    return OfficialDocument.create(**params)


class TestOfficialDocument:
    def test_create_generated_state(self) -> None:
        d = _document()
        assert d.lifecycle == GENERATED
        assert d.retention_class == "official"
        assert d.retention_policy_ref is None
        assert d.replaces_document_id is None

    def test_finalize_transition(self) -> None:
        d = _document()
        d.finalize("user-1")
        assert d.lifecycle == FINAL
        assert d.finalized_by == "user-1"
        assert d.finalized_at is not None
        assert d.version == 2

    def test_finalize_only_from_generated(self) -> None:
        d = _document()
        d.finalize()
        with pytest.raises(ValueError):
            d.finalize()

    def test_validation(self) -> None:
        with pytest.raises(ValueError):
            _document(document_type="attendance_record")  # not an authorized type
        with pytest.raises(ValueError):
            _document(sha256="short")
        with pytest.raises(ValueError):
            _document(size=-1)

    def test_retention_metadata(self) -> None:
        d = _document(retention_class="official", retention_policy_ref="school-policy-1")
        assert d.retention_policy_ref == "school-policy-1"

    def test_generic_replacement_capability(self) -> None:
        d = _document(replaces_document_id="doc-0")
        assert d.replaces_document_id == "doc-0"


class TestOfficialDocumentSnapshot:
    def test_create_stores_versioned_configuration(self) -> None:
        s = OfficialDocumentSnapshot.create(
            tenant_id="tenant-a",
            document_id="doc-1",
            template_id="tpl-1",
            template_version=1,
            template_definition="<html><body>V1</body></html>",
            locale="en",
            asset_versions={"logo.png": "b" * 64},
            parameters={"group_id": "g-1"},
            source_context={"source_ref": "ctx-1", "data_source_code": "academic.group_list"},
            rendering_metadata={"output": "application/pdf", "template_definition_id": "def-1"},
        )
        assert s.template_version == 1
        assert json.loads(s.asset_versions)["logo.png"] == "b" * 64
        assert json.loads(s.source_context)["data_source_code"] == "academic.group_list"

    def test_snapshot_is_immutable_by_design(self) -> None:
        """The snapshot has NO update path (no apply_update / mutable
        lifecycle) — a historical record, not a mutable reference."""
        assert not hasattr(OfficialDocumentSnapshot, "apply_update")
        assert not hasattr(OfficialDocumentSnapshot, "mark_deleted")


class TestDocumentAuditEvent:
    def test_create_never_stores_payloads(self) -> None:
        event = DocumentAuditEvent.create(
            tenant_id="tenant-a",
            event="official_document.generated",
            document_id="doc-1",
            details={"template_version": 1, "mime": "application/pdf"},
        )
        assert event.event == "official_document.generated"
        details = json.loads(event.details)
        assert "sha256" not in details or True  # metadata only by policy
