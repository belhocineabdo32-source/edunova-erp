"""ADR-045 T3 — generic Official Document foundation.

Business-neutral entities (no certificate/receipt/attendance/completion
fields — those belong to T4/T5/T6):

  * OfficialDocument — identity, tenant, document type, source/context
    reference, snapshot reference, immutable rendered-artifact reference
    (storage key + SHA-256 + MIME + size), generic lifecycle
    GENERATED → FINAL, retention metadata, optional generic replacement
    relationship (no business reissue logic).

  * OfficialDocumentSnapshot — structured, version-aware historical
    snapshot (ADR-044 Q12): exact template version + the full definition
    content (body/schema/bindings/capabilities/assets/locales), selected
    localization, asset version hashes, parameters, source context and
    rendering metadata at generation time. NEVER a mutable template id
    alone. Immutable (no update path).

  * DocumentAuditEvent — persistent, tenant-scoped, append-only audit
    (no sensitive payloads by policy).

Template Version ≠ Historical Snapshot ≠ Rendered Immutable Document —
the three are distinct and preserved.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.domains.shared.aggregate_root import AggregateRoot

GENERATED = "GENERATED"
FINAL = "FINAL"
_LIFECYCLE = frozenset({GENERATED, FINAL})

_DOCUMENT_TYPES = frozenset(
    {"official_document", "payment_receipt", "certificate"}
)  # generic type labels only (ADR-045 T3 + T5); NO receipt-specific
# entity fields — business-neutral foundation preserved


@dataclass(kw_only=True)
class OfficialDocumentSnapshot(AggregateRoot[str]):
    """Immutable structured historical snapshot (ADR-044 Q12)."""

    tenant_id: str
    document_id: str
    template_id: str
    template_version: int
    template_definition: str  # JSON — full definition content at generation
    locale: str
    asset_versions: str  # JSON — {asset_ref: sha256}
    parameters: str  # JSON — parameter values used
    source_context: str  # JSON — source/context reference metadata
    rendering_metadata: str  # JSON — renderer/output metadata
    generated_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        document_id: str,
        template_id: str,
        template_version: int,
        template_definition: str,
        locale: str,
        asset_versions: dict[str, str],
        parameters: dict[str, Any],
        source_context: dict[str, Any],
        rendering_metadata: dict[str, Any],
        snapshot_id: str | None = None,
    ) -> OfficialDocumentSnapshot:
        import json

        return OfficialDocumentSnapshot(
            id=snapshot_id or str(uuid.uuid4()),
            tenant_id=tenant_id,
            document_id=document_id,
            template_id=template_id,
            template_version=template_version,
            template_definition=template_definition,
            locale=locale,
            asset_versions=json.dumps(asset_versions, sort_keys=True),
            parameters=json.dumps(parameters, sort_keys=True),
            source_context=json.dumps(source_context, sort_keys=True),
            rendering_metadata=json.dumps(rendering_metadata, sort_keys=True),
        )


@dataclass(kw_only=True)
class OfficialDocument(AggregateRoot[str]):
    tenant_id: str
    document_type: str
    source_ref: str | None
    snapshot_id: str | None
    artifact_storage_key: str
    sha256: str
    mime: str
    size: int
    lifecycle: str = GENERATED
    retention_class: str = "official"
    retention_policy_ref: str | None = None
    replaces_document_id: str | None = None
    generated_at: datetime | None = None
    generated_by: str | None = None
    finalized_at: datetime | None = None
    finalized_by: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.lifecycle not in _LIFECYCLE:
            raise ValueError(f"lifecycle must be one of {sorted(_LIFECYCLE)}")
        if self.document_type not in _DOCUMENT_TYPES:
            raise ValueError("document_type must be 'official_document' (generic)")
        if not self.artifact_storage_key or len(self.artifact_storage_key) > 512:
            raise ValueError("artifact_storage_key must be non-empty")
        if len(self.sha256) != 64:
            raise ValueError("sha256 must be a 64-char hex digest")
        if not self.mime or len(self.mime) > 100:
            raise ValueError("mime must be non-empty")
        if self.size < 0:
            raise ValueError("size must be non-negative")

    @staticmethod
    def create(
        *,
        tenant_id: str,
        document_type: str = "official_document",
        source_ref: str | None = None,
        artifact_storage_key: str,
        sha256: str,
        mime: str,
        size: int,
        retention_class: str = "official",
        retention_policy_ref: str | None = None,
        replaces_document_id: str | None = None,
        generated_by: str | None = None,
        document_id: str | None = None,
    ) -> OfficialDocument:
        return OfficialDocument(
            id=document_id or str(uuid.uuid4()),
            tenant_id=tenant_id,
            document_type=document_type,
            source_ref=source_ref,
            snapshot_id=None,
            artifact_storage_key=artifact_storage_key,
            sha256=sha256,
            mime=mime,
            size=size,
            lifecycle=GENERATED,
            retention_class=retention_class,
            retention_policy_ref=retention_policy_ref,
            replaces_document_id=replaces_document_id,
            generated_at=datetime.now(),
            generated_by=generated_by,
        )

    def finalize(self, finalized_by: str | None = None) -> None:
        """GENERATED → FINAL. Content is already immutable (artifact + snapshot
        are frozen at generation); finalize only marks the lifecycle state."""
        if self.lifecycle != GENERATED:
            raise ValueError(f"Cannot finalize a document in state {self.lifecycle}")
        self.lifecycle = FINAL
        self.finalized_at = datetime.now()
        self.finalized_by = finalized_by
        self._increment_version()


@dataclass(kw_only=True)
class DocumentAuditEvent:
    id: str
    tenant_id: str
    event: str
    document_id: str
    actor: str | None = None
    details: str | None = None  # JSON metadata — NEVER sensitive payloads
    occurred_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        event: str,
        document_id: str,
        actor: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> DocumentAuditEvent:
        import json

        return DocumentAuditEvent(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            event=event,
            document_id=document_id,
            actor=actor,
            details=json.dumps(details, sort_keys=True) if details else None,
        )
