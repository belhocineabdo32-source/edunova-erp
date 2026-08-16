from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class CertificateConfigPayload(BaseModel):
    template_id: str
    template_version: int
    locale: str | None = None
    numbering_enabled: bool = False
    numbering_prefix: str = "CERT-"
    eligible_level_ids: list[str] = Field(default_factory=list)
    active_policy_id: str | None = None


class CompletionPolicyPayload(BaseModel):
    code: str
    name: str
    criteria: list[dict[str, Any]]
    is_active: bool = True


class EligibilityPayload(BaseModel):
    achievement_context_type: str
    context_ref: str
    student_id: str | None = None
    administrative_approval: bool = False


class IssuePayload(BaseModel):
    achievement_context_type: str
    context_ref: str
    student_id: str | None = None
    administrative_approval: bool = False
    idempotency_key: str | None = None
