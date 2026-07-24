import re
from dataclasses import dataclass


@dataclass(frozen=True)
class EnrollmentNumber:
    value: str

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            raise ValueError("Enrollment number must not be empty")
        if not re.match(r"^ENR-\d{4}-\d{6}$", self.value):
            raise ValueError("Enrollment number must match pattern ENR-YYYY-NNNNNN")

    def __str__(self) -> str:
        return self.value
