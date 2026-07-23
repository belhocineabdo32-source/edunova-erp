from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.subject import Subject
from app.repositories.base_repository import BaseRepository


class SubjectRepository(BaseRepository[Subject]):
    model = Subject

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    # ---------------------------------
    # By Id
    # ---------------------------------

    def get_by_id(
        self,
        subject_id: str,
    ) -> Subject | None:

        return self.get(subject_id)

    # ---------------------------------
    # By Code
    # ---------------------------------

    def get_by_code(
        self,
        school_id: str,
        code: str,
    ) -> Subject | None:

        return self.query.filter(
            Subject.school_id == school_id,
            Subject.code == code,
        ).first()

    # ---------------------------------
    # By Name
    # ---------------------------------

    def get_by_name(
        self,
        school_id: str,
        name: str,
    ) -> Subject | None:

        return self.query.filter(
            Subject.school_id == school_id,
            Subject.name == name,
        ).first()

    # ---------------------------------
    # Exists Code
    # ---------------------------------

    def exists_code(
        self,
        school_id: str,
        code: str,
    ) -> bool:

        return (
            self.get_by_code(
                school_id,
                code,
            )
            is not None
        )

    # ---------------------------------
    # Exists Name
    # ---------------------------------

    def exists_name(
        self,
        school_id: str,
        name: str,
    ) -> bool:

        return (
            self.get_by_name(
                school_id,
                name,
            )
            is not None
        )

    # ---------------------------------
    # List By School
    # ---------------------------------

    def list_by_school(
        self,
        school_id: str,
    ) -> list[Subject]:

        return (
            self.query.filter(
                Subject.school_id == school_id,
            )
            .order_by(
                Subject.display_order,
                Subject.name,
            )
            .all()
        )
