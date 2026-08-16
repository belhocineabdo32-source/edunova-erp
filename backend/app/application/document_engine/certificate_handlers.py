"""ADR-045 T4 — Certificate handlers part 1: configuration, completion
policy, eligibility evaluation. Part 2 (certificate_issuance_handlers.py)
implements draft/issue/revoke/reissue/download.

Certificate domain consumes authoritative data (enrollment status via the
ORM model, level existence via the level repository, student via the ORM
model) and owns none of it. No raw SQL, no arbitrary Python, no mutation
of enrollment/attendance/Finance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.application.document_engine.certificate_eligibility import (
    EligibilityRequest,
    EligibilityResult,
    evaluate_eligibility,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.document_engine.entities.certificate import (
    CertificateConfig,
    CompletionPolicy,
)
from app.domains.shared.result import Failure, Result
from app.infrastructure.persistence.document_engine.certificate_repositories import (
    SqlAlchemyCertificateConfigRepository,
    SqlAlchemyCompletionPolicyRepository,
)
from app.infrastructure.persistence.document_engine.template_repositories import (
    SqlAlchemyTemplateVersionRepository,
)

ACHIEVEMENT_CONTEXTS = (
    "LEVEL_COMPLETION",
    "COURSE_COMPLETION",
    "WORKSHOP_COMPLETION",
    "TRAINING_COMPLETION",
)


# --------------------------------------------------------------------------
# Certificate configuration (template + locale + optional numbering +
# eligible Levels + active policy) — Q5/Q6/Q9
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class ConfigureCertificatesCommand:
    tenant_id: str
    template_id: str
    template_version: int
    locale: str | None = None
    numbering_enabled: bool = False
    numbering_prefix: str = "CERT-"
    eligible_level_ids: list[str] | None = None
    active_policy_id: str | None = None


class ConfigureCertificatesHandler:
    def __init__(
        self,
        configs: SqlAlchemyCertificateConfigRepository,
        versions: SqlAlchemyTemplateVersionRepository,
        policies: SqlAlchemyCompletionPolicyRepository,
        uow: UnitOfWork,
    ) -> None:
        self._configs = configs
        self._versions = versions
        self._policies = policies
        self._uow = uow

    def handle(self, command: ConfigureCertificatesCommand) -> Result[CertificateConfig, Failure]:
        version = self._versions.get_by_number(command.template_id, command.template_version)
        if version is None or version.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="VALIDATION", message="Referenced template version not found in tenant"))
        if command.active_policy_id is not None:
            policy = self._policies.get_by_id(command.active_policy_id)
            if policy is None or policy.tenant_id != command.tenant_id:
                return Result.failure(Failure(code="VALIDATION", message="Referenced completion policy not found in tenant"))
        existing = self._configs.get_by_tenant(command.tenant_id)
        try:
            if existing is None:
                config = CertificateConfig.create(
                    tenant_id=command.tenant_id,
                    template_id=command.template_id,
                    template_version=command.template_version,
                    locale=command.locale,
                    numbering_enabled=command.numbering_enabled,
                    numbering_prefix=command.numbering_prefix,
                    eligible_level_ids=command.eligible_level_ids,
                    active_policy_id=command.active_policy_id,
                )
                self._configs.add(config)
            else:
                existing.apply_update({
                    "template_id": command.template_id,
                    "template_version": command.template_version,
                    "locale": command.locale,
                    "numbering_enabled": command.numbering_enabled,
                    "numbering_prefix": command.numbering_prefix,
                    "eligible_level_ids": command.eligible_level_ids,
                    "active_policy_id": command.active_policy_id,
                })
                self._configs.update(existing)
                config = existing
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._uow.commit()
        return Result.success(config)


class GetCertificateConfigHandler:
    def __init__(self, configs: SqlAlchemyCertificateConfigRepository) -> None:
        self._configs = configs

    def handle(self, tenant_id: str) -> CertificateConfig | None:
        return self._configs.get_by_tenant(tenant_id)


# --------------------------------------------------------------------------
# Completion Policy CRUD — schema-driven, validated, school-configurable
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class CreatePolicyCommand:
    tenant_id: str
    code: str
    name: str
    criteria: list[dict[str, Any]]
    is_active: bool = True


class CreatePolicyHandler:
    def __init__(
        self,
        policies: SqlAlchemyCompletionPolicyRepository,
        uow: UnitOfWork,
    ) -> None:
        self._policies = policies
        self._uow = uow

    def handle(self, command: CreatePolicyCommand) -> Result[CompletionPolicy, Failure]:
        if self._policies.exists_code(command.tenant_id, command.code):
            return Result.failure(Failure(code="CONFLICT", message=f"Policy code {command.code!r} already exists in tenant"))
        try:
            policy = CompletionPolicy.create(
                tenant_id=command.tenant_id,
                code=command.code,
                name=command.name,
                criteria=command.criteria,
                is_active=command.is_active,
            )
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._policies.add(policy)
        self._uow.commit()
        return Result.success(policy)


class ListPoliciesHandler:
    def __init__(self, policies: SqlAlchemyCompletionPolicyRepository) -> None:
        self._policies = policies

    def handle(self, tenant_id: str) -> list[CompletionPolicy]:
        return self._policies.list_by_tenant(tenant_id)


# --------------------------------------------------------------------------
# Eligibility evaluation (deterministic; issue-agnostic)
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class EvaluateEligibilityCommand:
    tenant_id: str
    achievement_context_type: str
    context_ref: str
    student_id: str | None = None
    administrative_approval: bool = False


class EvaluateEligibilityHandler:
    def __init__(
        self,
        configs: SqlAlchemyCertificateConfigRepository,
        policies: SqlAlchemyCompletionPolicyRepository,
    ) -> None:
        self._configs = configs
        self._policies = policies

    def handle(
        self, command: EvaluateEligibilityCommand, session,
    ) -> Result[EligibilityResult, Failure]:
        if command.achievement_context_type not in ACHIEVEMENT_CONTEXTS:
            return Result.failure(Failure(code="VALIDATION", message="Unsupported achievement context"))
        config = self._configs.get_by_tenant(command.tenant_id)
        if config is None:
            return Result.failure(Failure(code="VALIDATION", message="Certificate configuration is not set"))
        policy = (
            self._policies.get_by_id(config.active_policy_id)
            if config.active_policy_id else None
        )
        if policy is None:
            return Result.failure(Failure(code="VALIDATION", message="No active completion policy configured"))
        result = evaluate_eligibility(
            session,
            EligibilityRequest(
                tenant_id=command.tenant_id,
                achievement_context_type=command.achievement_context_type,
                context_ref=command.context_ref,
                student_id=command.student_id,
                administrative_approval=command.administrative_approval,
            ),
            policy,
            config,
        )
        return Result.success(result)
