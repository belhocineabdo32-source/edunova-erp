from __future__ import annotations

from dataclasses import dataclass

from app.domains.assessment.value_objects.assessment_type import AssessmentType
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class AssessmentRecommendation(Entity[str]):
    id: str  # was recommendation_id
    student_id: str
    assessment_id: str
    assessment_type: AssessmentType
    recommendation_type: str  # "support" or "advancement"
    recommendation: str  # "needs_support", "needs_enrichment", "retake_recommended",
    # "ready_to_advance", "needs_reinforcement", "not_ready"
    notes: str = ""
    audit_info: AuditInfo | None = None
