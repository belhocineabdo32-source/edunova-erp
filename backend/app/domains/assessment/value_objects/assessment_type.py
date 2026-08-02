from __future__ import annotations


class AssessmentType:
    PLACEMENT = "PLACEMENT"
    UNIT_TEST = "UNIT_TEST"
    PROGRESS_TEST = "PROGRESS_TEST"
    MID_PROGRAM_REVIEW = "MID_PROGRAM_REVIEW"
    FINAL_ASSESSMENT = "FINAL_ASSESSMENT"
    CERTIFICATE_EVALUATION = "CERTIFICATE_EVALUATION"

    @classmethod
    def valid_types(cls) -> set[str]:
        return {
            cls.PLACEMENT,
            cls.UNIT_TEST,
            cls.PROGRESS_TEST,
            cls.MID_PROGRAM_REVIEW,
            cls.FINAL_ASSESSMENT,
            cls.CERTIFICATE_EVALUATION,
        }

    @classmethod
    def is_valid(cls, value: str) -> bool:
        return value in cls.valid_types()
