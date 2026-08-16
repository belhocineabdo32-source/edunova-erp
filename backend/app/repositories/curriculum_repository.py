from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.curriculum import Curriculum
from app.repositories.base_repository import BaseRepository


class CurriculumRepository(BaseRepository[Curriculum]):
    """Legacy-parity read-only helper (ADR-044 Phase 1 — mirrors the legacy
    ProgramRepository pattern: used by application validators for same-tenant
    existence checks; single-writer discipline retained)."""

    model = Curriculum

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def get_by_id(
        self,
        curriculum_id: str,
    ) -> Curriculum | None:
        return self.get(curriculum_id)
