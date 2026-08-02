from __future__ import annotations

from app.domains.assessment.value_objects.assessment_type import AssessmentType


class AssessmentTriggerPolicy:
    def should_trigger_progress_test(
        self, completed_unit_count: int, trigger_interval: int
    ) -> bool:
        if trigger_interval <= 0:
            return False
        return completed_unit_count > 0 and completed_unit_count % trigger_interval == 0

    def should_trigger_mid_program_review(
        self, total_units: int, completed_unit_count: int
    ) -> bool:
        if total_units <= 0:
            return False
        halfway = total_units // 2
        return completed_unit_count == halfway

    def should_trigger_final_assessment(
        self, total_units: int, completed_unit_count: int, all_unit_tests_passed: bool
    ) -> bool:
        return completed_unit_count >= total_units and all_unit_tests_passed

    def get_type_for_unit_completion(
        self,
        completed_unit_count: int,
        total_units: int,
        trigger_interval: int,
        all_unit_tests_passed: bool,
    ) -> str | None:
        if self.should_trigger_final_assessment(
            total_units, completed_unit_count, all_unit_tests_passed
        ):
            return AssessmentType.FINAL_ASSESSMENT
        if self.should_trigger_progress_test(completed_unit_count, trigger_interval):
            return AssessmentType.PROGRESS_TEST
        if self.should_trigger_mid_program_review(total_units, completed_unit_count):
            return AssessmentType.MID_PROGRAM_REVIEW
        return AssessmentType.UNIT_TEST
