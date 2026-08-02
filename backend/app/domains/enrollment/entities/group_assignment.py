from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

from app.domains.shared.entity import Entity
from app.domains.shared.identifier import EnrollmentId


@dataclass(kw_only=True)
class GroupAssignment(Entity[str]):
    """Group assignment history record — aggregate-owned (ADR-029 §6.6).

    Persisted in ``enrollment_group_assignments``; ``ended_at`` closes the
    previous record on reassignment (append-only, contiguous history).
    ``_persisted`` tracks whether the record already exists in storage so the
    repository can insert only new records.
    """

    enrollment_id: EnrollmentId = field(default_factory=lambda: EnrollmentId(""))
    group_id: str = ""
    assigned_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    ended_at: datetime | None = None
    _persisted: bool = field(default=False, repr=False)

    @property
    def is_active(self) -> bool:
        return self.ended_at is None

    @classmethod
    def create(cls, enrollment_id: EnrollmentId, group_id: str) -> "GroupAssignment":
        return cls(
            id=str(uuid4()),
            enrollment_id=enrollment_id,
            group_id=group_id,
            assigned_at=datetime.now(timezone.utc),
            ended_at=None,
            _persisted=False,
        )

    def close(self, ended_at: datetime | None = None) -> None:
        self.ended_at = ended_at or datetime.now(timezone.utc)
