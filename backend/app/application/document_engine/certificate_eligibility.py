"""ADR-045 T4 — deterministic eligibility evaluation (Q5/Q6/Q7).

Evaluates a school-configurable Completion Policy against authoritative
domain data. No raw SQL, no arbitrary Python, no invented academic truth;
enrollment lookups use the ORM models (certified shape — tenant-anchored).
Course/workshop/training contexts have NO authoritative completion domain
in the current model — DOCUMENTED GAP: those contexts rely on the
administrative-approval criterion (the issuer confirms completion).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from app.domains.document_engine.entities.certificate import CompletionPolicy
from app.domains.document_engine.entities.certificate import (
    CertificateConfig,
)


@dataclass(frozen=True)
class EligibilityRequest:
    tenant_id: str
    achievement_context_type: str
    context_ref: str
    student_id: str | None = None
    administrative_approval: bool = False


@dataclass(frozen=True)
class CriterionResult:
    criterion: dict[str, Any]
    passed: bool
    detail: str


@dataclass(frozen=True)
class EligibilityResult:
    eligible: bool
    criteria_results: list[CriterionResult]
    policy_id: str | None
    policy_snapshot: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "eligible": self.eligible,
            "policy_id": self.policy_id,
            "criteria_results": [
                {"type": r.criterion.get("type"), "passed": r.passed, "detail": r.detail}
                for r in self.criteria_results
            ],
        }


def _enrollment_status(session, tenant_id: str, student_id: str, level_id: str) -> str | None:
    """Authoritative enrollment status for a student+level (ORM model —
    certified shape; no raw SQL)."""
    from app.models.enrollment import Enrollment

    row = (
        session.query(Enrollment)
        .filter(
            Enrollment.school_id == tenant_id,
            Enrollment.student_id == student_id,
            Enrollment.level_id == level_id,
        )
        .order_by(Enrollment.created_at.desc())
        .first()
    )
    if row is None:
        return None
    return row.status.value if hasattr(row.status, "value") else str(row.status)


def _level_exists(session, tenant_id: str, level_id: str) -> bool:
    from app.infrastructure.persistence.program.level_repository import (
        SqlAlchemyLevelRepository,
    )
    from app.domains.program.identifiers import LevelId

    repo = SqlAlchemyLevelRepository(session, tenant_id=tenant_id)
    return repo.get_by_id(LevelId(level_id)) is not None


def evaluate_eligibility(
    session,
    request: EligibilityRequest,
    policy: CompletionPolicy | None,
    config: CertificateConfig,
) -> EligibilityResult:
    """Evaluate the configured policy for the achievement context.

    LEVEL_COMPLETION criteria:
      * enrollment_status — the student's authoritative enrollment status
        for the level must be in the required list;
      * level_eligible — the level must be in the school's eligible list.
    COURSE/WORKSHOP/TRAINING: no authoritative completion domain exists
    (documented gap) — the administrative-approval criterion is the
    supported completion signal.
    """
    results: list[CriterionResult] = []
    criteria = policy.criteria_list() if policy is not None else []
    eligible = True
    for criterion in criteria:
        ctype = criterion.get("type")
        passed = False
        detail = ""
        if ctype == "enrollment_status":
            if request.achievement_context_type != "LEVEL_COMPLETION":
                detail = "enrollment_status applies to LEVEL_COMPLETION only"
            elif not request.student_id:
                detail = "student_id is required for enrollment_status"
            else:
                status = _enrollment_status(
                    session, request.tenant_id, request.student_id, request.context_ref,
                )
                required = criterion.get("statuses", [])
                passed = status in required
                detail = f"enrollment status={status!r}; required={required}"
        elif ctype == "level_eligible":
            if request.achievement_context_type != "LEVEL_COMPLETION":
                detail = "level_eligible applies to LEVEL_COMPLETION only"
            else:
                passed = request.context_ref in config.eligible_levels()
                detail = (
                    "level in eligible list"
                    if passed
                    else "level NOT in the school's eligible list"
                )
        elif ctype == "administrative_approval":
            passed = request.administrative_approval
            detail = "administrative approval granted" if passed else "administrative approval required"
        results.append(CriterionResult(criterion=criterion, passed=passed, detail=detail))
        if not passed:
            eligible = False
    return EligibilityResult(
        eligible=eligible,
        criteria_results=results,
        policy_id=policy.id if policy is not None else None,
        policy_snapshot=json.loads(policy.criteria) if policy is not None else {},
    )
