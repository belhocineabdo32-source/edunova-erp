from __future__ import annotations

from app.domains.assessment.value_objects.assessment_type import AssessmentType


class RetakePolicy:
    def is_retake_allowed(self, assessment_type: AssessmentType) -> bool:
        return assessment_type in {
            AssessmentType.UNIT_TEST,
            AssessmentType.PROGRESS_TEST,
            AssessmentType.FINAL_ASSESSMENT,
            AssessmentType.CERTIFICATE_EVALUATION,
        }

    def requires_admin_approval(self, assessment_type: AssessmentType) -> bool:
        return assessment_type in {
            AssessmentType.FINAL_ASSESSMENT,
            AssessmentType.CERTIFICATE_EVALUATION,
        }
