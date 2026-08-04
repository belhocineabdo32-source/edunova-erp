from __future__ import annotations

from app.domains.admission.exceptions.invalid_admission_configuration import (
    InvalidAdmissionConfigurationError,
)
from app.domains.admission.exceptions.invalid_admission_state import (
    InvalidAdmissionStateError,
)

__all__ = [
    "InvalidAdmissionConfigurationError",
    "InvalidAdmissionStateError",
]