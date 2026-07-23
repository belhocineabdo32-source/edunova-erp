from __future__ import annotations

from sqlalchemy.orm import Session

from app.services.base_service import BaseService
from app.models.subject import Subject
from app.repositories.subject_repository import SubjectRepository
from app.schemas.subject import (
    SubjectCreate,
    SubjectUpdate,
)
from app.exceptions.subjects import (
    SubjectAlreadyExistsException,
    SubjectNotFoundException,
)


class SubjectService(BaseService):
    def __init__(
        self,
        db: Session,
    ) -> None:

        super().__init__(db)

        self.repo = SubjectRepository(db)

    # ---------------------------------
    # Helpers
    # ---------------------------------

    def _get_subject(
        self,
        subject_id: str,
        school_id: str,
    ) -> Subject:

        subject = self.repo.get_by_id(
            subject_id,
        )

        if subject is None or subject.school_id != school_id:
            raise SubjectNotFoundException()

        return subject

    # ---------------------------------
    # List
    # ---------------------------------

    def list_subjects(
        self,
        school_id: str,
    ) -> list[Subject]:

        return self.repo.list_by_school(
            school_id,
        )

    # ---------------------------------
    # Get
    # ---------------------------------

    def get_subject(
        self,
        subject_id: str,
        school_id: str,
    ) -> Subject:

        return self._get_subject(
            subject_id,
            school_id,
        )

    # ---------------------------------
    # Create
    # ---------------------------------

    def create_subject(
        self,
        school_id: str,
        data: SubjectCreate,
    ) -> Subject:

        if self.repo.exists_code(
            school_id,
            data.code,
        ):
            raise SubjectAlreadyExistsException("Subject code already exists.")

        if self.repo.exists_name(
            school_id,
            data.name,
        ):
            raise SubjectAlreadyExistsException("Subject name already exists.")

        subject = Subject(
            school_id=school_id,
            **data.model_dump(),
        )

        with self.uow:
            self.repo.add(subject)

            self.uow.commit()

        return subject

    # ---------------------------------
    # Update
    # ---------------------------------

    def update_subject(
        self,
        subject_id: str,
        school_id: str,
        data: SubjectUpdate,
    ) -> Subject:

        subject = self._get_subject(
            subject_id,
            school_id,
        )

        values = data.model_dump(
            exclude_unset=True,
        )

        if "code" in values:
            existing = self.repo.get_by_code(
                school_id,
                values["code"],
            )

            if existing and existing.id != subject.id:
                raise SubjectAlreadyExistsException("Subject code already exists.")

        if "name" in values:
            existing = self.repo.get_by_name(
                school_id,
                values["name"],
            )

            if existing and existing.id != subject.id:
                raise SubjectAlreadyExistsException("Subject name already exists.")

        for field, value in values.items():
            setattr(
                subject,
                field,
                value,
            )

        with self.uow:
            self.repo.update(subject)

            self.uow.commit()

        return subject

    # ---------------------------------
    # Delete
    # ---------------------------------

    def delete_subject(
        self,
        subject_id: str,
        school_id: str,
    ) -> None:

        subject = self._get_subject(
            subject_id,
            school_id,
        )

        with self.uow:
            self.repo.delete(subject)

            self.uow.commit()
