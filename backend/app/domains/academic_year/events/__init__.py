from __future__ import annotations

from app.domains.academic_year.events.academic_year_closed import (
    AcademicYearClosed,
)
from app.domains.academic_year.events.academic_year_created import (
    AcademicYearCreated,
)
from app.domains.academic_year.events.academic_year_reactivated import (
    AcademicYearReactivated,
)
from app.domains.academic_year.events.academic_year_updated import (
    AcademicYearUpdated,
)

__all__ = [
    "AcademicYearClosed",
    "AcademicYearCreated",
    "AcademicYearReactivated",
    "AcademicYearUpdated",
]
