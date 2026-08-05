from __future__ import annotations

from app.domains.subject.events.subject_activated import SubjectActivated
from app.domains.subject.events.subject_created import SubjectCreated
from app.domains.subject.events.subject_deactivated import SubjectDeactivated
from app.domains.subject.events.subject_updated import SubjectUpdated

__all__ = [
    "SubjectActivated",
    "SubjectCreated",
    "SubjectDeactivated",
    "SubjectUpdated",
]