from __future__ import annotations

from uuid import uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.repositories import AssessmentRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.assessment.assessment_mapper import (
    assessment_to_row,
    note_to_row,
    result_to_row,
    row_to_assessment,
    row_to_note,
    row_to_result,
    row_to_skill_result,
    skill_result_to_row,
)
from app.infrastructure.persistence.assessment.assessment_table import (
    assessment_note_table,
    assessment_result_table,
    assessment_table,
    skill_result_table,
)


class SqlAlchemyAssessmentRepository(AssessmentRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def next_id(self) -> str:
        return str(uuid4())

    def add(self, assessment: Assessment) -> None:
        self._session.execute(
            insert(assessment_table).values(**assessment_to_row(assessment))
        )
        self._save_children(assessment)

    def get_by_id(self, assessment_id: str) -> Assessment | None:
        row = (
            self._session.execute(
                select(assessment_table).where(
                    assessment_table.c.id == assessment_id
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None

        assessment_obj = row_to_assessment(row)
        self._load_children(assessment_obj)
        return assessment_obj

    def exists_by_id(self, id: str) -> bool:
        result = self._session.execute(
            select(assessment_table.c.id).where(assessment_table.c.id == id)
        ).first()
        return result is not None

    def update(self, assessment: Assessment) -> None:
        expected_version = assessment._base_token.version
        result = self._session.execute(
            update(assessment_table)
            .where(assessment_table.c.id == assessment.id)
            .where(assessment_table.c.version == expected_version)
            .values(**assessment_to_row(assessment))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Assessment",
                detail=f"Assessment {assessment.id} was modified by another transaction",
            )

        self._delete_children(assessment.id)
        self._save_children(assessment)

    def list_all(self) -> list[Assessment]:
        rows = (
            self._session.execute(
                select(assessment_table).order_by(
                    assessment_table.c.created_at
                )
            )
            .mappings()
            .all()
        )
        assessments = [row_to_assessment(r) for r in rows]
        for a in assessments:
            self._load_children(a)
        return assessments

    def list_by_status(self, status: str) -> list[Assessment]:
        rows = (
            self._session.execute(
                select(assessment_table)
                .where(assessment_table.c.status == status)
                .order_by(assessment_table.c.created_at)
            )
            .mappings()
            .all()
        )
        assessments = [row_to_assessment(r) for r in rows]
        for a in assessments:
            self._load_children(a)
        return assessments

    def list_by_type(self, assessment_type: str) -> list[Assessment]:
        rows = (
            self._session.execute(
                select(assessment_table)
                .where(
                    assessment_table.c.assessment_type == assessment_type
                )
                .order_by(assessment_table.c.created_at)
            )
            .mappings()
            .all()
        )
        assessments = [row_to_assessment(r) for r in rows]
        for a in assessments:
            self._load_children(a)
        return assessments

    def list_by_group(self, group_id: str) -> list[Assessment]:
        rows = (
            self._session.execute(
                select(assessment_table)
                .where(assessment_table.c.group_id == group_id)
                .order_by(assessment_table.c.created_at)
            )
            .mappings()
            .all()
        )
        assessments = [row_to_assessment(r) for r in rows]
        for a in assessments:
            self._load_children(a)
        return assessments

    def list_by_student(self, student_id: str) -> list[Assessment]:
        rows = (
            self._session.execute(
                select(assessment_table)
                .join(
                    assessment_result_table,
                    assessment_table.c.id
                    == assessment_result_table.c.assessment_id,
                )
                .where(
                    assessment_result_table.c.student_id == student_id
                )
                .order_by(assessment_table.c.created_at)
                .distinct()
            )
            .mappings()
            .all()
        )
        assessments = [row_to_assessment(r) for r in rows]
        for a in assessments:
            self._load_children(a)
        return assessments

    def get(self, object_id: str) -> Assessment | None:
        return self.get_by_id(object_id)

    def remove(self, assessment: Assessment) -> None:
        self._delete_children(assessment.id)
        self._session.execute(
            delete(assessment_table).where(
                assessment_table.c.id == assessment.id
            )
        )

    def exists(self, **filters: object) -> bool:
        query = select(assessment_table.c.id)
        for key, value in filters.items():
            column = getattr(assessment_table.c, key, None)
            if column is not None:
                query = query.where(column == value)
            else:
                msg = f"Unknown filter column: {key}"
                raise ValueError(msg)
        result = self._session.execute(query).first()
        return result is not None

    def _load_children(self, assessment: Assessment) -> None:
        result_rows = (
            self._session.execute(
                select(assessment_result_table)
                .where(
                    assessment_result_table.c.assessment_id
                    == assessment.id
                )
                .order_by(assessment_result_table.c.recorded_at)
            )
            .mappings()
            .all()
        )
        for rr in result_rows:
            result_obj = row_to_result(rr)
            skill_rows = (
                self._session.execute(
                    select(skill_result_table).where(
                        skill_result_table.c.result_id == rr["id"]
                    )
                )
                .mappings()
                .all()
            )
            for sr in skill_rows:
                result_obj.skill_results.append(
                    row_to_skill_result(sr)
                )
            assessment.results.append(result_obj)

        note_rows = (
            self._session.execute(
                select(assessment_note_table)
                .where(
                    assessment_note_table.c.assessment_id
                    == assessment.id
                )
            )
            .mappings()
            .all()
        )
        for nr in note_rows:
            assessment.notes.append(row_to_note(nr))

    def _save_children(self, assessment: Assessment) -> None:
        for result in assessment.results:
            result_row = result_to_row(result, assessment.id)
            self._session.execute(
                insert(assessment_result_table).values(**result_row)
            )
            for skill in result.skill_results:
                self._session.execute(
                    insert(skill_result_table).values(
                        **skill_result_to_row(skill, str(result.id))
                    )
                )
        for note in assessment.notes:
            self._session.execute(
                insert(assessment_note_table).values(
                    **note_to_row(note, assessment.id)
                )
            )

    def _delete_children(self, assessment_id: str) -> None:
        result_ids = [
            r["id"]
            for r in self._session.execute(
                select(assessment_result_table.c.id).where(
                    assessment_result_table.c.assessment_id
                    == assessment_id
                )
            ).mappings().all()
        ]
        for rid in result_ids:
            self._session.execute(
                delete(skill_result_table).where(
                    skill_result_table.c.result_id == rid
                )
            )
        self._session.execute(
            delete(assessment_result_table).where(
                assessment_result_table.c.assessment_id == assessment_id
            )
        )
        self._session.execute(
            delete(assessment_note_table).where(
                assessment_note_table.c.assessment_id == assessment_id
            )
        )
