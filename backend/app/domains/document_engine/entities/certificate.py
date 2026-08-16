"""ADR-045 T4 — Certificate domain (business entities).

Distinct from Level/Curriculum/Program/Subject/Enrollment/Attendance/
Finance/OfficialDocument — certificates consume authoritative data but
own none of it. Q7 preserved: achievement contexts are polymorphic and
never require a Level.

* CertificateConfig — per-tenant certificate configuration: template,
  locale, OPTIONAL numbering (Q9), eligible Level ids (Q6), active
  Completion Policy reference.
* CompletionPolicy — school-configurable, schema-driven completion
  criteria (Q5). No universal hard-coded rule; unknown criterion types
  are rejected. Criteria are grounded in authoritative domain data
  (enrollment status, level eligibility) or administrative approval;
  course/workshop/training completion has NO authoritative domain source
  in the current model — documented gap: those contexts rely on the
  administrative-approval criterion.
* Certificate — the issued credential record: achievement context
  (LEVEL/COURSE/WORKSHOP/TRAINING), context reference, subject student
  reference (optional), policy + policy content snapshot, eligibility
  evaluation, optional number, lifecycle DRAFT→ISSUED→REVOKED, reissue
  chain (original preserved), T3 official-document + snapshot references.
* CertificateAuditEvent — tenant-scoped append-only audit (no payloads).
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.domains.shared.aggregate_root import AggregateRoot

DRAFT = "DRAFT"
ISSUED = "ISSUED"
REVOKED = "REVOKED"
_LIFECYCLE = frozenset({DRAFT, ISSUED, REVOKED})

ACHIEVEMENT_CONTEXTS = frozenset(
    {
        "LEVEL_COMPLETION",
        "COURSE_COMPLETION",
        "WORKSHOP_COMPLETION",
        "TRAINING_COMPLETION",
    }
)

_MUTABLE_CONFIG = frozenset(
    {
        "template_id",
        "template_version",
        "locale",
        "numbering_enabled",
        "numbering_prefix",
        "eligible_level_ids",
        "active_policy_id",
    }
)

_MUTABLE_POLICY = frozenset({"name", "criteria", "is_active"})


def _validate_criteria(criteria: Any) -> None:
    if not isinstance(criteria, list) or not criteria:
        raise ValueError("Completion policy criteria must be a non-empty list")
    allowed_types = {
        "enrollment_status",
        "level_eligible",
        "administrative_approval",
    }
    for criterion in criteria:
        if not isinstance(criterion, dict):
            raise ValueError("Each criterion must be an object")
        ctype = criterion.get("type")
        if ctype not in allowed_types:
            raise ValueError(
                f"Unsupported criterion type {ctype!r} "
                f"(allowed: {sorted(allowed_types)})"
            )
        if ctype == "enrollment_status":
            statuses = criterion.get("statuses")
            if not isinstance(statuses, list) or not statuses:
                raise ValueError(
                    "enrollment_status criterion requires a non-empty 'statuses' list"
                )
            for status in statuses:
                if not isinstance(status, str):
                    raise ValueError("enrollment_status entries must be strings")


@dataclass(kw_only=True)
class CertificateConfig(AggregateRoot[str]):
    tenant_id: str
    template_id: str
    template_version: int
    locale: str | None = None
    numbering_enabled: bool = False
    numbering_prefix: str = "CERT-"
    next_sequence: int = 1
    eligible_level_ids: str = "[]"  # JSON list
    active_policy_id: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.template_id or len(self.template_id) > 36:
            raise ValueError("template_id must be non-empty")
        if self.template_version < 1:
            raise ValueError("template_version must be ≥1")
        if not self.numbering_prefix or len(self.numbering_prefix) > 20:
            raise ValueError("numbering_prefix must be non-empty and ≤20 chars")

    @staticmethod
    def create(
        *,
        tenant_id: str,
        template_id: str,
        template_version: int,
        locale: str | None = None,
        numbering_enabled: bool = False,
        numbering_prefix: str = "CERT-",
        eligible_level_ids: list[str] | None = None,
        active_policy_id: str | None = None,
        config_id: str | None = None,
    ) -> CertificateConfig:
        return CertificateConfig(
            id=config_id or str(uuid.uuid4()),
            tenant_id=tenant_id,
            template_id=template_id,
            template_version=template_version,
            locale=locale,
            numbering_enabled=numbering_enabled,
            numbering_prefix=numbering_prefix,
            eligible_level_ids=json.dumps(eligible_level_ids or [], sort_keys=True),
            active_policy_id=active_policy_id,
        )

    def apply_update(self, changes: dict[str, Any]) -> None:
        unknown = set(changes) - _MUTABLE_CONFIG
        if unknown:
            raise ValueError(f"Unsupported certificate config fields: {sorted(unknown)}")
        if "eligible_level_ids" in changes:
            if not isinstance(changes["eligible_level_ids"], list):
                raise ValueError("eligible_level_ids must be a list")
            changes = dict(changes)
            changes["eligible_level_ids"] = json.dumps(changes["eligible_level_ids"], sort_keys=True)
        for field_name, new_value in changes.items():
            if getattr(self, field_name) != new_value:
                setattr(self, field_name, new_value)
                self._increment_version()

    def eligible_levels(self) -> list[str]:
        return json.loads(self.eligible_level_ids or "[]")

    def issue_number(self) -> str | None:
        if not self.numbering_enabled:
            return None
        number = f"{self.numbering_prefix}{self.next_sequence:06d}"
        self.next_sequence += 1
        self._increment_version()
        return number


@dataclass(kw_only=True)
class CompletionPolicy(AggregateRoot[str]):
    tenant_id: str
    code: str
    name: str
    criteria: str  # JSON — validated on create/update
    is_active: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.code or len(self.code) > 50:
            raise ValueError("code must be non-empty and ≤50 chars")
        if not self.name or len(self.name) > 100:
            raise ValueError("name must be non-empty and ≤100 chars")

    @staticmethod
    def create(
        *,
        tenant_id: str,
        code: str,
        name: str,
        criteria: list[dict[str, Any]],
        is_active: bool = True,
        policy_id: str | None = None,
    ) -> CompletionPolicy:
        _validate_criteria(criteria)
        return CompletionPolicy(
            id=policy_id or str(uuid.uuid4()),
            tenant_id=tenant_id,
            code=code,
            name=name,
            criteria=json.dumps(criteria, sort_keys=True),
            is_active=is_active,
        )

    def apply_update(self, changes: dict[str, Any]) -> None:
        unknown = set(changes) - _MUTABLE_POLICY
        if unknown:
            raise ValueError(f"Unsupported policy fields: {sorted(unknown)}")
        if "criteria" in changes:
            _validate_criteria(changes["criteria"])
            changes = dict(changes)
            changes["criteria"] = json.dumps(changes["criteria"], sort_keys=True)
        for field_name, new_value in changes.items():
            if getattr(self, field_name) != new_value:
                setattr(self, field_name, new_value)
                self._increment_version()

    def criteria_list(self) -> list[dict[str, Any]]:
        return json.loads(self.criteria)


@dataclass(kw_only=True)
class Certificate(AggregateRoot[str]):
    tenant_id: str
    achievement_context_type: str
    context_ref: str
    student_id: str | None
    policy_id: str | None
    policy_snapshot: str = "{}"  # JSON — policy content at issuance
    eligibility_evaluation: str = "{}"  # JSON — criteria results at issuance
    certificate_number: str | None = None
    lifecycle: str = DRAFT
    official_document_id: str | None = None
    snapshot_id: str | None = None
    reissued_from_id: str | None = None
    reissued_to_id: str | None = None
    issued_at: datetime | None = None
    issued_by: str | None = None
    revoked_at: datetime | None = None
    revoked_by: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.achievement_context_type not in ACHIEVEMENT_CONTEXTS:
            raise ValueError(f"Unsupported achievement context {self.achievement_context_type!r}")
        if not self.context_ref or len(self.context_ref) > 200:
            raise ValueError("context_ref must be non-empty and ≤200 chars")
        if self.lifecycle not in _LIFECYCLE:
            raise ValueError(f"lifecycle must be one of {sorted(_LIFECYCLE)}")

    @staticmethod
    def create(
        *,
        tenant_id: str,
        achievement_context_type: str,
        context_ref: str,
        student_id: str | None = None,
        policy_id: str | None = None,
        policy_snapshot: dict[str, Any] | None = None,
        eligibility_evaluation: dict[str, Any] | None = None,
        certificate_number: str | None = None,
        reissued_from_id: str | None = None,
        certificate_id: str | None = None,
    ) -> Certificate:
        return Certificate(
            id=certificate_id or str(uuid.uuid4()),
            tenant_id=tenant_id,
            achievement_context_type=achievement_context_type,
            context_ref=context_ref,
            student_id=student_id,
            policy_id=policy_id,
            policy_snapshot=json.dumps(policy_snapshot or {}, sort_keys=True),
            eligibility_evaluation=json.dumps(eligibility_evaluation or {}, sort_keys=True),
            certificate_number=certificate_number,
            lifecycle=DRAFT,
            reissued_from_id=reissued_from_id,
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )

    def issue(self, issued_by: str | None = None) -> None:
        if self.lifecycle != DRAFT:
            raise ValueError(f"Cannot issue a certificate in state {self.lifecycle}")
        self.lifecycle = ISSUED
        self.issued_at = datetime.now()
        self.issued_by = issued_by
        self._increment_version()

    def revoke(self, revoked_by: str | None = None) -> None:
        if self.lifecycle != ISSUED:
            raise ValueError(f"Cannot revoke a certificate in state {self.lifecycle}")
        self.lifecycle = REVOKED
        self.revoked_at = datetime.now()
        self.revoked_by = revoked_by
        self._increment_version()

    def attach_replacement(self, replacement_id: str) -> None:
        """Record the reissue chain target on the original (never mutated
        otherwise)."""
        self.reissued_to_id = replacement_id
        self._increment_version()


@dataclass(kw_only=True)
class CertificateAuditEvent:
    id: str
    tenant_id: str
    event: str
    certificate_id: str
    actor: str | None = None
    details: str | None = None  # JSON metadata — never payloads
    occurred_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        event: str,
        certificate_id: str,
        actor: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> CertificateAuditEvent:
        return CertificateAuditEvent(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            event=event,
            certificate_id=certificate_id,
            actor=actor,
            details=json.dumps(details, sort_keys=True) if details else None,
        )
