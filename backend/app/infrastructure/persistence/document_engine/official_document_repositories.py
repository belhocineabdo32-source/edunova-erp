"""ADR-045 T3 — tenant-scoped Official Document repositories."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from app.domains.document_engine.entities.official_document import (
    DocumentAuditEvent,
    OfficialDocument,
    OfficialDocumentSnapshot,
)
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.document_engine.official_document_tables import (
    document_audit_events_table,
    official_document_snapshots_table,
    official_documents_table,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SqlAlchemyOfficialDocumentRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, document: OfficialDocument) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            insert(official_documents_table).values(
                id=document.id,
                tenant_id=document.tenant_id,
                document_type=document.document_type,
                source_ref=document.source_ref,
                snapshot_id=document.snapshot_id,
                artifact_storage_key=document.artifact_storage_key,
                sha256=document.sha256,
                mime=document.mime,
                size=document.size,
                lifecycle=document.lifecycle,
                retention_class=document.retention_class,
                retention_policy_ref=document.retention_policy_ref,
                replaces_document_id=document.replaces_document_id,
                generated_at=document.generated_at,
                generated_by=document.generated_by,
                finalized_at=document.finalized_at,
                finalized_by=document.finalized_by,
                created_at=document.created_at or now,
                updated_at=document.updated_at or now,
                version=document.version,
            )
        )

    def update(self, document: OfficialDocument) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected = document._base_version
        result = self._session.execute(
            update(official_documents_table)
            .where(official_documents_table.c.id == document.id)
            .where(official_documents_table.c.tenant_id == self._tenant_id)
            .where(official_documents_table.c.version == expected)
            .values(
                lifecycle=document.lifecycle,
                finalized_at=document.finalized_at,
                finalized_by=document.finalized_by,
                updated_at=_now(),
                version=document.version,
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="OfficialDocument",
                detail="Official document was modified by another transaction",
            )
        document._base_version = document.version

    def get_by_id(self, document_id: str) -> OfficialDocument | None:
        query = select(official_documents_table).where(
            official_documents_table.c.id == document_id
        )
        if self._tenant_id is not None:
            query = query.where(
                official_documents_table.c.tenant_id == self._tenant_id
            )
        row = self._session.execute(query).mappings().first()
        return self._row_to_entity(row) if row else None

    def list_by_tenant(self, tenant_id: str) -> list[OfficialDocument]:
        rows = self._session.execute(
            select(official_documents_table)
            .where(official_documents_table.c.tenant_id == tenant_id)
            .order_by(official_documents_table.c.created_at.desc())
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> OfficialDocument:
        d = OfficialDocument(
            id=row["id"],
            tenant_id=row["tenant_id"],
            document_type=row["document_type"],
            source_ref=row["source_ref"],
            snapshot_id=row["snapshot_id"],
            artifact_storage_key=row["artifact_storage_key"],
            sha256=row["sha256"],
            mime=row["mime"],
            size=row["size"],
            lifecycle=row["lifecycle"],
            retention_class=row["retention_class"],
            retention_policy_ref=row["retention_policy_ref"],
            replaces_document_id=row["replaces_document_id"],
            generated_at=row["generated_at"],
            generated_by=row["generated_by"],
            finalized_at=row["finalized_at"],
            finalized_by=row["finalized_by"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
        d._version = row["version"]
        d._base_version = row["version"]
        return d


class SqlAlchemyOfficialDocumentSnapshotRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, snapshot: OfficialDocumentSnapshot) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(official_document_snapshots_table).values(
                id=snapshot.id,
                tenant_id=snapshot.tenant_id,
                document_id=snapshot.document_id,
                template_id=snapshot.template_id,
                template_version=snapshot.template_version,
                template_definition=snapshot.template_definition,
                locale=snapshot.locale,
                asset_versions=snapshot.asset_versions,
                parameters=snapshot.parameters,
                source_context=snapshot.source_context,
                rendering_metadata=snapshot.rendering_metadata,
                generated_at=snapshot.generated_at or _now(),
            )
        )

    def get_by_id(self, snapshot_id: str) -> OfficialDocumentSnapshot | None:
        query = select(official_document_snapshots_table).where(
            official_document_snapshots_table.c.id == snapshot_id
        )
        if self._tenant_id is not None:
            query = query.where(
                official_document_snapshots_table.c.tenant_id == self._tenant_id
            )
        row = self._session.execute(query).mappings().first()
        return self._row_to_entity(row) if row else None

    def get_by_document(
        self, tenant_id: str, document_id: str,
    ) -> OfficialDocumentSnapshot | None:
        row = self._session.execute(
            select(official_document_snapshots_table).where(
                official_document_snapshots_table.c.tenant_id == tenant_id,
                official_document_snapshots_table.c.document_id == document_id,
            )
        ).mappings().first()
        return self._row_to_entity(row) if row else None

    @staticmethod
    def _row_to_entity(row) -> OfficialDocumentSnapshot:
        return OfficialDocumentSnapshot(
            id=row["id"],
            tenant_id=row["tenant_id"],
            document_id=row["document_id"],
            template_id=row["template_id"],
            template_version=row["template_version"],
            template_definition=row["template_definition"],
            locale=row["locale"],
            asset_versions=row["asset_versions"],
            parameters=row["parameters"],
            source_context=row["source_context"],
            rendering_metadata=row["rendering_metadata"],
            generated_at=row["generated_at"],
        )


class SqlAlchemyDocumentAuditRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, event: DocumentAuditEvent) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(document_audit_events_table).values(
                id=event.id,
                tenant_id=event.tenant_id,
                event=event.event,
                document_id=event.document_id,
                actor=event.actor,
                details=event.details,
                occurred_at=event.occurred_at or _now(),
            )
        )

    def list_by_document(
        self, tenant_id: str, document_id: str,
    ) -> list[DocumentAuditEvent]:
        rows = self._session.execute(
            select(document_audit_events_table)
            .where(document_audit_events_table.c.tenant_id == tenant_id)
            .where(document_audit_events_table.c.document_id == document_id)
            .order_by(document_audit_events_table.c.occurred_at)
        ).mappings().all()
        return [
            DocumentAuditEvent(
                id=r["id"],
                tenant_id=r["tenant_id"],
                event=r["event"],
                document_id=r["document_id"],
                actor=r["actor"],
                details=r["details"],
                occurred_at=r["occurred_at"],
            )
            for r in rows
        ]
