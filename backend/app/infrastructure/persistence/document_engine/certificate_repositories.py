"""ADR-045 T4 — tenant-scoped certificate repositories."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from app.domains.document_engine.entities.certificate import (
    Certificate,
    CertificateAuditEvent,
    CertificateConfig,
    CompletionPolicy,
)
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.document_engine.certificate_tables import (
    certificate_audit_events_table,
    certificate_config_table,
    certificates_table,
    completion_policy_table,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SqlAlchemyCertificateConfigRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, config: CertificateConfig) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            insert(certificate_config_table).values(
                id=config.id, tenant_id=config.tenant_id,
                template_id=config.template_id, template_version=config.template_version,
                locale=config.locale, numbering_enabled=config.numbering_enabled,
                numbering_prefix=config.numbering_prefix, next_sequence=config.next_sequence,
                eligible_level_ids=config.eligible_level_ids,
                active_policy_id=config.active_policy_id,
                created_at=config.created_at or now, updated_at=config.updated_at or now,
                version=config.version,
            )
        )

    def update(self, config: CertificateConfig) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected = config._base_version
        result = self._session.execute(
            update(certificate_config_table)
            .where(certificate_config_table.c.id == config.id)
            .where(certificate_config_table.c.tenant_id == self._tenant_id)
            .where(certificate_config_table.c.version == expected)
            .values(
                template_id=config.template_id, template_version=config.template_version,
                locale=config.locale, numbering_enabled=config.numbering_enabled,
                numbering_prefix=config.numbering_prefix, next_sequence=config.next_sequence,
                eligible_level_ids=config.eligible_level_ids,
                active_policy_id=config.active_policy_id,
                updated_at=_now(), version=config.version,
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(entity_type="CertificateConfig", detail="Certificate config was modified by another transaction")
        config._base_version = config.version

    def get_by_tenant(self, tenant_id: str) -> CertificateConfig | None:
        row = self._session.execute(
            select(certificate_config_table).where(certificate_config_table.c.tenant_id == tenant_id).limit(1)
        ).mappings().first()
        return self._row_to_entity(row) if row else None

    @staticmethod
    def _row_to_entity(row) -> CertificateConfig:
        c = CertificateConfig(
            id=row["id"], tenant_id=row["tenant_id"],
            template_id=row["template_id"], template_version=row["template_version"],
            locale=row["locale"], numbering_enabled=row["numbering_enabled"],
            numbering_prefix=row["numbering_prefix"], next_sequence=row["next_sequence"],
            eligible_level_ids=row["eligible_level_ids"],
            active_policy_id=row["active_policy_id"],
            created_at=row["created_at"], updated_at=row["updated_at"],
        )
        c._version = row["version"]
        c._base_version = row["version"]
        return c


class SqlAlchemyCompletionPolicyRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, policy: CompletionPolicy) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            insert(completion_policy_table).values(
                id=policy.id, tenant_id=policy.tenant_id, code=policy.code,
                name=policy.name, criteria=policy.criteria, is_active=policy.is_active,
                created_at=policy.created_at or now, updated_at=policy.updated_at or now,
                version=policy.version,
            )
        )

    def update(self, policy: CompletionPolicy) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected = policy._base_version
        result = self._session.execute(
            update(completion_policy_table)
            .where(completion_policy_table.c.id == policy.id)
            .where(completion_policy_table.c.tenant_id == self._tenant_id)
            .where(completion_policy_table.c.version == expected)
            .values(name=policy.name, criteria=policy.criteria, is_active=policy.is_active,
                    updated_at=_now(), version=policy.version)
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(entity_type="CompletionPolicy", detail="Completion policy was modified by another transaction")
        policy._base_version = policy.version

    def get_by_id(self, policy_id: str) -> CompletionPolicy | None:
        query = select(completion_policy_table).where(completion_policy_table.c.id == policy_id)
        if self._tenant_id is not None:
            query = query.where(completion_policy_table.c.tenant_id == self._tenant_id)
        row = self._session.execute(query).mappings().first()
        return self._row_to_entity(row) if row else None

    def get_by_code(self, tenant_id: str, code: str) -> CompletionPolicy | None:
        row = self._session.execute(
            select(completion_policy_table).where(
                completion_policy_table.c.tenant_id == tenant_id,
                completion_policy_table.c.code == code,
            )
        ).mappings().first()
        return self._row_to_entity(row) if row else None

    def exists_code(self, tenant_id: str, code: str) -> bool:
        return self.get_by_code(tenant_id, code) is not None

    def list_by_tenant(self, tenant_id: str) -> list[CompletionPolicy]:
        rows = self._session.execute(
            select(completion_policy_table).where(completion_policy_table.c.tenant_id == tenant_id).order_by(completion_policy_table.c.name)
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> CompletionPolicy:
        p = CompletionPolicy(
            id=row["id"], tenant_id=row["tenant_id"], code=row["code"],
            name=row["name"], criteria=row["criteria"], is_active=row["is_active"],
            created_at=row["created_at"], updated_at=row["updated_at"],
        )
        p._version = row["version"]
        p._base_version = row["version"]
        return p


class SqlAlchemyCertificateRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, certificate: Certificate) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            insert(certificates_table).values(
                id=certificate.id, tenant_id=certificate.tenant_id,
                achievement_context_type=certificate.achievement_context_type,
                context_ref=certificate.context_ref, student_id=certificate.student_id,
                policy_id=certificate.policy_id, policy_snapshot=certificate.policy_snapshot,
                eligibility_evaluation=certificate.eligibility_evaluation,
                certificate_number=certificate.certificate_number,
                lifecycle=certificate.lifecycle,
                official_document_id=certificate.official_document_id,
                snapshot_id=certificate.snapshot_id,
                reissued_from_id=certificate.reissued_from_id,
                reissued_to_id=certificate.reissued_to_id,
                issued_at=certificate.issued_at, issued_by=certificate.issued_by,
                revoked_at=certificate.revoked_at, revoked_by=certificate.revoked_by,
                created_at=certificate.created_at or now, updated_at=certificate.updated_at or now,
                version=certificate.version,
            )
        )
        certificate._base_version = certificate.version

    def update(self, certificate: Certificate) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected = certificate._base_version
        result = self._session.execute(
            update(certificates_table)
            .where(certificates_table.c.id == certificate.id)
            .where(certificates_table.c.tenant_id == self._tenant_id)
            .where(certificates_table.c.version == expected)
            .values(
                certificate_number=certificate.certificate_number,
                lifecycle=certificate.lifecycle,
                official_document_id=certificate.official_document_id,
                snapshot_id=certificate.snapshot_id,
                reissued_to_id=certificate.reissued_to_id,
                issued_at=certificate.issued_at, issued_by=certificate.issued_by,
                revoked_at=certificate.revoked_at, revoked_by=certificate.revoked_by,
                updated_at=_now(), version=certificate.version,
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(entity_type="Certificate", detail="Certificate was modified by another transaction")
        certificate._base_version = certificate.version

    def get_by_id(self, certificate_id: str) -> Certificate | None:
        query = select(certificates_table).where(certificates_table.c.id == certificate_id)
        if self._tenant_id is not None:
            query = query.where(certificates_table.c.tenant_id == self._tenant_id)
        row = self._session.execute(query).mappings().first()
        return self._row_to_entity(row) if row else None

    def get_active_by_context(
        self, tenant_id: str, achievement_context_type: str, context_ref: str,
    ) -> Certificate | None:
        """An ISSUED (or DRAFT) certificate for the same identity prevents
        duplicate issuance (reissue only from REVOKED)."""
        row = self._session.execute(
            select(certificates_table).where(
                certificates_table.c.tenant_id == tenant_id,
                certificates_table.c.achievement_context_type == achievement_context_type,
                certificates_table.c.context_ref == context_ref,
                certificates_table.c.lifecycle.in_(("DRAFT", "ISSUED")),
            ).limit(1)
        ).mappings().first()
        return self._row_to_entity(row) if row else None

    def list_by_tenant(self, tenant_id: str) -> list[Certificate]:
        rows = self._session.execute(
            select(certificates_table).where(certificates_table.c.tenant_id == tenant_id).order_by(certificates_table.c.created_at.desc())
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> Certificate:
        c = Certificate(
            id=row["id"], tenant_id=row["tenant_id"],
            achievement_context_type=row["achievement_context_type"],
            context_ref=row["context_ref"], student_id=row["student_id"],
            policy_id=row["policy_id"], policy_snapshot=row["policy_snapshot"],
            eligibility_evaluation=row["eligibility_evaluation"],
            certificate_number=row["certificate_number"], lifecycle=row["lifecycle"],
            official_document_id=row["official_document_id"], snapshot_id=row["snapshot_id"],
            reissued_from_id=row["reissued_from_id"], reissued_to_id=row["reissued_to_id"],
            issued_at=row["issued_at"], issued_by=row["issued_by"],
            revoked_at=row["revoked_at"], revoked_by=row["revoked_by"],
            created_at=row["created_at"], updated_at=row["updated_at"],
        )
        c._version = row["version"]
        c._base_version = row["version"]
        return c


class SqlAlchemyCertificateAuditRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, event: CertificateAuditEvent) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(certificate_audit_events_table).values(
                id=event.id, tenant_id=event.tenant_id, event=event.event,
                certificate_id=event.certificate_id, actor=event.actor,
                details=event.details, occurred_at=event.occurred_at or _now(),
            )
        )

    def list_by_certificate(self, tenant_id: str, certificate_id: str) -> list[CertificateAuditEvent]:
        rows = self._session.execute(
            select(certificate_audit_events_table).where(
                certificate_audit_events_table.c.tenant_id == tenant_id,
                certificate_audit_events_table.c.certificate_id == certificate_id,
            ).order_by(certificate_audit_events_table.c.occurred_at)
        ).mappings().all()
        return [
            CertificateAuditEvent(
                id=r["id"], tenant_id=r["tenant_id"], event=r["event"],
                certificate_id=r["certificate_id"], actor=r["actor"],
                details=r["details"], occurred_at=r["occurred_at"],
            )
            for r in rows
        ]
