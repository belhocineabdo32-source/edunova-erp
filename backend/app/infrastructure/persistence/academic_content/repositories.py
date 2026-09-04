"""MAS Academic Content Knowledge Base — tenant-scoped repositories (foundation).

Commit-free (UoW-owned), tenant-scoped. Same ``_scoped`` convention as the
Books repositories: a ``None`` tenant_id means unscoped (used only by
framework/admin code); ``add`` requires a tenant_id. Mapping is inline.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domains.academic_content.entities import (
    AgeGroup,
    AcademicLesson,
    AcademicSkill,
    AcademicUnit,
    AssessmentMapping,
    AssessmentPlan,
    AssessmentSection,
    BookLevelMapping,
    LearningObjective,
    MasLevel,
)
from app.domains.academic_content.identifiers import (
    AcademicLessonId,
    AcademicSkillId,
    AcademicUnitId,
    AgeGroupId,
    AssessmentMappingId,
    AssessmentPlanId,
    AssessmentSectionId,
    BookLevelMappingId,
    LearningObjectiveId,
    MasLevelId,
)
from app.domains.academic_content.repositories import (
    AcademicLessonRepository,
    AcademicSkillRepository,
    AcademicUnitRepository,
    AgeGroupRepository,
    AssessmentMappingRepository,
    AssessmentPlanRepository,
    AssessmentSectionRepository,
    BookLevelMappingRepository,
    LearningObjectiveRepository,
    MasLevelRepository,
)
from app.infrastructure.persistence.academic_content.tables import (
    academic_assessment_mapping_table,
    academic_assessment_plan_table,
    academic_lesson_table,
    academic_mas_level_table,
    academic_skill_table,
    academic_unit_table,
    age_group_table,
    assessment_section_table,
    book_level_mapping_table,
    learning_objective_table,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class _Scoped:
    def __init__(self, session: Session, tenant_id: str | None, table) -> None:
        self._session = session
        self._tenant_id = tenant_id
        self.table = table

    def _scoped(self, query):
        if self._tenant_id is None:
            return query
        return query.where(self.table.c.tenant_id == self._tenant_id)


class SqlAlchemyMasLevelRepository(_Scoped, MasLevelRepository):
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        super().__init__(session, tenant_id, academic_mas_level_table)

    def add(self, e: MasLevel) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            academic_mas_level_table.insert().values(
                id=str(e.id), school_id=self._tenant_id, tenant_id=e.tenant_id,
                mas_level_number=e.mas_level_number, code=e.code, name=e.name,
                status=e.status, source_type=e.source_type, source_name=e.source_name,
                publisher=e.publisher, edition=e.edition,
                source_reference=e.source_reference, source_url=e.source_url,
                retrieved_at=e.retrieved_at, confidence=e.confidence,
                owner_supplied=e.owner_supplied,
                created_at=e.created_at or now, created_by=e.created_by,
                updated_at=e.updated_at or now, updated_by=e.updated_by,
                version=e.version,
            )
        )

    def exists_number(self, tenant_id: str, mas_level_number: int) -> bool:
        row = self._session.execute(
            select(academic_mas_level_table.c.id).where(
                academic_mas_level_table.c.tenant_id == tenant_id,
                academic_mas_level_table.c.mas_level_number == mas_level_number,
            ).limit(1)
        ).first()
        return row is not None

    def get_by_id(self, _id: str) -> MasLevel | None:
        row = self._session.execute(
            self._scoped(select(academic_mas_level_table).where(
                academic_mas_level_table.c.id == _id))
        ).mappings().first()
        return self._row_to_entity(row) if row else None

    def list_by_tenant(self, tenant_id: str) -> list[MasLevel]:
        rows = self._session.execute(
            select(academic_mas_level_table).where(
                academic_mas_level_table.c.tenant_id == tenant_id
            ).order_by(academic_mas_level_table.c.mas_level_number)
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> MasLevel:
        e = MasLevel(
            id=MasLevelId(row["id"]), tenant_id=row["tenant_id"],
            mas_level_number=row["mas_level_number"], code=row["code"],
            name=row["name"], status=row["status"], source_type=row["source_type"],
            source_name=row["source_name"], publisher=row["publisher"],
            edition=row["edition"], source_reference=row["source_reference"],
            source_url=row["source_url"], retrieved_at=row["retrieved_at"],
            confidence=row["confidence"], owner_supplied=row["owner_supplied"],
            created_at=row["created_at"], created_by=row["created_by"],
            updated_at=row["updated_at"], updated_by=row["updated_by"],
        )
        e._version = row["version"]
        e._base_version = row["version"]
        return e


class SqlAlchemyAgeGroupRepository(_Scoped, AgeGroupRepository):
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        super().__init__(session, tenant_id, age_group_table)

    def add(self, e: AgeGroup) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            age_group_table.insert().values(
                id=str(e.id), school_id=self._tenant_id, tenant_id=e.tenant_id,
                mas_level_id=e.mas_level_id,
                recommended_age_min=e.recommended_age_min,
                recommended_age_max=e.recommended_age_max,
                source_target_audience=e.source_target_audience, status=e.status,
                source_type=e.source_type, source_name=e.source_name,
                publisher=e.publisher, edition=e.edition,
                source_reference=e.source_reference, source_url=e.source_url,
                retrieved_at=e.retrieved_at, confidence=e.confidence,
                owner_supplied=e.owner_supplied,
                created_at=e.created_at or now, created_by=e.created_by,
                updated_at=e.updated_at or now, updated_by=e.updated_by,
                version=e.version,
            )
        )

    def exists_for_level(self, tenant_id: str, mas_level_id: str) -> bool:
        row = self._session.execute(
            select(age_group_table.c.id).where(
                age_group_table.c.tenant_id == tenant_id,
                age_group_table.c.mas_level_id == mas_level_id,
            ).limit(1)
        ).first()
        return row is not None

    def list_by_tenant(self, tenant_id: str) -> list[AgeGroup]:
        rows = self._session.execute(
            select(age_group_table).where(
                age_group_table.c.tenant_id == tenant_id
            ).order_by(age_group_table.c.mas_level_id)
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> AgeGroup:
        e = AgeGroup(
            id=AgeGroupId(row["id"]), tenant_id=row["tenant_id"],
            mas_level_id=row["mas_level_id"],
            recommended_age_min=row["recommended_age_min"],
            recommended_age_max=row["recommended_age_max"],
            source_target_audience=row["source_target_audience"],
            status=row["status"], source_type=row["source_type"],
            source_name=row["source_name"], publisher=row["publisher"],
            edition=row["edition"], source_reference=row["source_reference"],
            source_url=row["source_url"], retrieved_at=row["retrieved_at"],
            confidence=row["confidence"], owner_supplied=row["owner_supplied"],
            created_at=row["created_at"], created_by=row["created_by"],
            updated_at=row["updated_at"], updated_by=row["updated_by"],
        )
        e._version = row["version"]
        e._base_version = row["version"]
        return e


class SqlAlchemyBookLevelMappingRepository(_Scoped, BookLevelMappingRepository):
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        super().__init__(session, tenant_id, book_level_mapping_table)

    def add(self, e: BookLevelMapping) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            book_level_mapping_table.insert().values(
                id=str(e.id), school_id=self._tenant_id, tenant_id=e.tenant_id,
                source_book_id=e.source_book_id, mas_level_id=e.mas_level_id,
                series=e.series, subject_token=e.subject_token,
                unit_start=e.unit_start, unit_end=e.unit_end, half=e.half,
                display_order=e.display_order, status=e.status,
                source_type=e.source_type, source_name=e.source_name,
                publisher=e.publisher, edition=e.edition,
                source_reference=e.source_reference, source_url=e.source_url,
                retrieved_at=e.retrieved_at, confidence=e.confidence,
                owner_supplied=e.owner_supplied,
                created_at=e.created_at or now, created_by=e.created_by,
                updated_at=e.updated_at or now, updated_by=e.updated_by,
                version=e.version,
            )
        )

    def exists(self, tenant_id: str, source_book_id: str, mas_level_id: str,
               half: str | None) -> bool:
        row = self._session.execute(
            select(book_level_mapping_table.c.id).where(
                book_level_mapping_table.c.tenant_id == tenant_id,
                book_level_mapping_table.c.source_book_id == source_book_id,
                book_level_mapping_table.c.mas_level_id == mas_level_id,
                book_level_mapping_table.c.half == half,
            ).limit(1)
        ).first()
        return row is not None

    def list_by_mas_level(self, tenant_id: str, mas_level_id: str) -> list[BookLevelMapping]:
        rows = self._session.execute(
            select(book_level_mapping_table).where(
                book_level_mapping_table.c.tenant_id == tenant_id,
                book_level_mapping_table.c.mas_level_id == mas_level_id,
            ).order_by(book_level_mapping_table.c.display_order)
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> BookLevelMapping:
        e = BookLevelMapping(
            id=BookLevelMappingId(row["id"]), tenant_id=row["tenant_id"],
            source_book_id=row["source_book_id"], mas_level_id=row["mas_level_id"],
            series=row["series"], subject_token=row["subject_token"],
            unit_start=row["unit_start"], unit_end=row["unit_end"], half=row["half"],
            display_order=row["display_order"], status=row["status"],
            source_type=row["source_type"], source_name=row["source_name"],
            publisher=row["publisher"], edition=row["edition"],
            source_reference=row["source_reference"], source_url=row["source_url"],
            retrieved_at=row["retrieved_at"], confidence=row["confidence"],
            owner_supplied=row["owner_supplied"],
            created_at=row["created_at"], created_by=row["created_by"],
            updated_at=row["updated_at"], updated_by=row["updated_by"],
        )
        e._version = row["version"]
        e._base_version = row["version"]
        return e


class SqlAlchemyAcademicUnitRepository(_Scoped, AcademicUnitRepository):
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        super().__init__(session, tenant_id, academic_unit_table)

    def add(self, e: AcademicUnit) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            academic_unit_table.insert().values(
                id=str(e.id), school_id=self._tenant_id, tenant_id=e.tenant_id,
                source_book_id=e.source_book_id, unit_number=e.unit_number,
                code=e.code, title=e.title, display_order=e.display_order,
                status=e.status, source_type=e.source_type, source_name=e.source_name,
                publisher=e.publisher, edition=e.edition,
                source_reference=e.source_reference, source_url=e.source_url,
                retrieved_at=e.retrieved_at, confidence=e.confidence,
                owner_supplied=e.owner_supplied,
                created_at=e.created_at or now, created_by=e.created_by,
                updated_at=e.updated_at or now, updated_by=e.updated_by,
                version=e.version,
            )
        )

    def exists(self, tenant_id: str, source_book_id: str, unit_number: int) -> bool:
        row = self._session.execute(
            select(academic_unit_table.c.id).where(
                academic_unit_table.c.tenant_id == tenant_id,
                academic_unit_table.c.source_book_id == source_book_id,
                academic_unit_table.c.unit_number == unit_number,
            ).limit(1)
        ).first()
        return row is not None

    def list_by_book(self, tenant_id: str, source_book_id: str) -> list[AcademicUnit]:
        rows = self._session.execute(
            select(academic_unit_table).where(
                academic_unit_table.c.tenant_id == tenant_id,
                academic_unit_table.c.source_book_id == source_book_id,
            ).order_by(academic_unit_table.c.unit_number)
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> AcademicUnit:
        e = AcademicUnit(
            id=AcademicUnitId(row["id"]), tenant_id=row["tenant_id"],
            source_book_id=row["source_book_id"], unit_number=row["unit_number"],
            code=row["code"], title=row["title"], display_order=row["display_order"],
            status=row["status"], source_type=row["source_type"],
            source_name=row["source_name"], publisher=row["publisher"],
            edition=row["edition"], source_reference=row["source_reference"],
            source_url=row["source_url"], retrieved_at=row["retrieved_at"],
            confidence=row["confidence"], owner_supplied=row["owner_supplied"],
            created_at=row["created_at"], created_by=row["created_by"],
            updated_at=row["updated_at"], updated_by=row["updated_by"],
        )
        e._version = row["version"]
        e._base_version = row["version"]
        return e


class SqlAlchemyAcademicLessonRepository(_Scoped, AcademicLessonRepository):
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        super().__init__(session, tenant_id, academic_lesson_table)

    def add(self, e: AcademicLesson) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            academic_lesson_table.insert().values(
                id=str(e.id), school_id=self._tenant_id, tenant_id=e.tenant_id,
                unit_id=e.unit_id, lesson_number=e.lesson_number, code=e.code,
                title=e.title, lesson_type=e.lesson_type,
                display_order=e.display_order, status=e.status,
                source_type=e.source_type, source_name=e.source_name,
                publisher=e.publisher, edition=e.edition,
                source_reference=e.source_reference, source_url=e.source_url,
                retrieved_at=e.retrieved_at, confidence=e.confidence,
                owner_supplied=e.owner_supplied,
                created_at=e.created_at or now, created_by=e.created_by,
                updated_at=e.updated_at or now, updated_by=e.updated_by,
                version=e.version,
            )
        )

    def exists(self, tenant_id: str, unit_id: str, lesson_number: int) -> bool:
        row = self._session.execute(
            select(academic_lesson_table.c.id).where(
                academic_lesson_table.c.tenant_id == tenant_id,
                academic_lesson_table.c.unit_id == unit_id,
                academic_lesson_table.c.lesson_number == lesson_number,
            ).limit(1)
        ).first()
        return row is not None

    def list_by_unit(self, tenant_id: str, unit_id: str) -> list[AcademicLesson]:
        rows = self._session.execute(
            select(academic_lesson_table).where(
                academic_lesson_table.c.tenant_id == tenant_id,
                academic_lesson_table.c.unit_id == unit_id,
            ).order_by(academic_lesson_table.c.lesson_number)
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> AcademicLesson:
        e = AcademicLesson(
            id=AcademicLessonId(row["id"]), tenant_id=row["tenant_id"],
            unit_id=row["unit_id"], lesson_number=row["lesson_number"], code=row["code"],
            title=row["title"], lesson_type=row["lesson_type"],
            display_order=row["display_order"], status=row["status"],
            source_type=row["source_type"], source_name=row["source_name"],
            publisher=row["publisher"], edition=row["edition"],
            source_reference=row["source_reference"], source_url=row["source_url"],
            retrieved_at=row["retrieved_at"], confidence=row["confidence"],
            owner_supplied=row["owner_supplied"],
            created_at=row["created_at"], created_by=row["created_by"],
            updated_at=row["updated_at"], updated_by=row["updated_by"],
        )
        e._version = row["version"]
        e._base_version = row["version"]
        return e


class SqlAlchemyAcademicSkillRepository(_Scoped, AcademicSkillRepository):
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        super().__init__(session, tenant_id, academic_skill_table)

    def add(self, e: AcademicSkill) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            academic_skill_table.insert().values(
                id=str(e.id), school_id=self._tenant_id, tenant_id=e.tenant_id,
                code=e.code, name=e.name, subject_token=e.subject_token,
                description=e.description, status=e.status,
                source_type=e.source_type, source_name=e.source_name,
                publisher=e.publisher, edition=e.edition,
                source_reference=e.source_reference, source_url=e.source_url,
                retrieved_at=e.retrieved_at, confidence=e.confidence,
                owner_supplied=e.owner_supplied,
                created_at=e.created_at or now, created_by=e.created_by,
                updated_at=e.updated_at or now, updated_by=e.updated_by,
                version=e.version,
            )
        )

    def exists(self, tenant_id: str, subject_token: str, code: str) -> bool:
        row = self._session.execute(
            select(academic_skill_table.c.id).where(
                academic_skill_table.c.tenant_id == tenant_id,
                academic_skill_table.c.subject_token == subject_token,
                academic_skill_table.c.code == code,
            ).limit(1)
        ).first()
        return row is not None

    def list_by_tenant(self, tenant_id: str) -> list[AcademicSkill]:
        rows = self._session.execute(
            select(academic_skill_table).where(
                academic_skill_table.c.tenant_id == tenant_id
            ).order_by(academic_skill_table.c.subject_token, academic_skill_table.c.code)
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> AcademicSkill:
        e = AcademicSkill(
            id=AcademicSkillId(row["id"]), tenant_id=row["tenant_id"], code=row["code"],
            name=row["name"], subject_token=row["subject_token"],
            description=row["description"], status=row["status"],
            source_type=row["source_type"], source_name=row["source_name"],
            publisher=row["publisher"], edition=row["edition"],
            source_reference=row["source_reference"], source_url=row["source_url"],
            retrieved_at=row["retrieved_at"], confidence=row["confidence"],
            owner_supplied=row["owner_supplied"],
            created_at=row["created_at"], created_by=row["created_by"],
            updated_at=row["updated_at"], updated_by=row["updated_by"],
        )
        e._version = row["version"]
        e._base_version = row["version"]
        return e


class SqlAlchemyLearningObjectiveRepository(_Scoped, LearningObjectiveRepository):
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        super().__init__(session, tenant_id, learning_objective_table)

    def add(self, e: LearningObjective) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            learning_objective_table.insert().values(
                id=str(e.id), school_id=self._tenant_id, tenant_id=e.tenant_id,
                unit_id=e.unit_id, lesson_id=e.lesson_id, skill_id=e.skill_id,
                description=e.description, status=e.status,
                source_type=e.source_type, source_name=e.source_name,
                publisher=e.publisher, edition=e.edition,
                source_reference=e.source_reference, source_url=e.source_url,
                retrieved_at=e.retrieved_at, confidence=e.confidence,
                owner_supplied=e.owner_supplied,
                created_at=e.created_at or now, created_by=e.created_by,
                updated_at=e.updated_at or now, updated_by=e.updated_by,
                version=e.version,
            )
        )

    def list_by_tenant(self, tenant_id: str) -> list[LearningObjective]:
        rows = self._session.execute(
            select(learning_objective_table).where(
                learning_objective_table.c.tenant_id == tenant_id
            )
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> LearningObjective:
        e = LearningObjective(
            id=LearningObjectiveId(row["id"]), tenant_id=row["tenant_id"],
            unit_id=row["unit_id"], lesson_id=row["lesson_id"], skill_id=row["skill_id"],
            description=row["description"], status=row["status"],
            source_type=row["source_type"], source_name=row["source_name"],
            publisher=row["publisher"], edition=row["edition"],
            source_reference=row["source_reference"], source_url=row["source_url"],
            retrieved_at=row["retrieved_at"], confidence=row["confidence"],
            owner_supplied=row["owner_supplied"],
            created_at=row["created_at"], created_by=row["created_by"],
            updated_at=row["updated_at"], updated_by=row["updated_by"],
        )
        e._version = row["version"]
        e._base_version = row["version"]
        return e


class SqlAlchemyAssessmentSectionRepository(_Scoped, AssessmentSectionRepository):
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        super().__init__(session, tenant_id, assessment_section_table)

    def add(self, e: AssessmentSection) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            assessment_section_table.insert().values(
                id=str(e.id), school_id=self._tenant_id, tenant_id=e.tenant_id,
                series=e.series, section_code=e.section_code, label=e.label,
                max_score=e.max_score, display_order=e.display_order, status=e.status,
                source_type=e.source_type, source_name=e.source_name,
                publisher=e.publisher, edition=e.edition,
                source_reference=e.source_reference, source_url=e.source_url,
                retrieved_at=e.retrieved_at, confidence=e.confidence,
                owner_supplied=e.owner_supplied,
                created_at=e.created_at or now, created_by=e.created_by,
                updated_at=e.updated_at or now, updated_by=e.updated_by,
                version=e.version,
            )
        )

    def exists(self, tenant_id: str, series: str, section_code: str) -> bool:
        row = self._session.execute(
            select(assessment_section_table.c.id).where(
                assessment_section_table.c.tenant_id == tenant_id,
                assessment_section_table.c.series == series,
                assessment_section_table.c.section_code == section_code,
            ).limit(1)
        ).first()
        return row is not None

    def list_by_tenant(self, tenant_id: str) -> list[AssessmentSection]:
        rows = self._session.execute(
            select(assessment_section_table).where(
                assessment_section_table.c.tenant_id == tenant_id
            ).order_by(assessment_section_table.c.series, assessment_section_table.c.display_order)
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> AssessmentSection:
        e = AssessmentSection(
            id=AssessmentSectionId(row["id"]), tenant_id=row["tenant_id"],
            series=row["series"], section_code=row["section_code"], label=row["label"],
            max_score=row["max_score"], display_order=row["display_order"],
            status=row["status"], source_type=row["source_type"],
            source_name=row["source_name"], publisher=row["publisher"],
            edition=row["edition"], source_reference=row["source_reference"],
            source_url=row["source_url"], retrieved_at=row["retrieved_at"],
            confidence=row["confidence"], owner_supplied=row["owner_supplied"],
            created_at=row["created_at"], created_by=row["created_by"],
            updated_at=row["updated_at"], updated_by=row["updated_by"],
        )
        e._version = row["version"]
        e._base_version = row["version"]
        return e


class SqlAlchemyAssessmentPlanRepository(_Scoped, AssessmentPlanRepository):
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        super().__init__(session, tenant_id, academic_assessment_plan_table)

    def add(self, e: AssessmentPlan) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            academic_assessment_plan_table.insert().values(
                id=str(e.id), school_id=self._tenant_id, tenant_id=e.tenant_id,
                name=e.name, test_type=e.test_type, series=e.series,
                max_total_score=e.max_total_score, status=e.status,
                source_type=e.source_type, source_name=e.source_name,
                publisher=e.publisher, edition=e.edition,
                source_reference=e.source_reference, source_url=e.source_url,
                retrieved_at=e.retrieved_at, confidence=e.confidence,
                owner_supplied=e.owner_supplied,
                created_at=e.created_at or now, created_by=e.created_by,
                updated_at=e.updated_at or now, updated_by=e.updated_by,
                version=e.version,
            )
        )

    def exists(self, tenant_id: str, test_type: str, series: str | None) -> bool:
        row = self._session.execute(
            select(academic_assessment_plan_table.c.id).where(
                academic_assessment_plan_table.c.tenant_id == tenant_id,
                academic_assessment_plan_table.c.test_type == test_type,
                academic_assessment_plan_table.c.series == series,
            ).limit(1)
        ).first()
        return row is not None

    def list_by_tenant(self, tenant_id: str) -> list[AssessmentPlan]:
        rows = self._session.execute(
            select(academic_assessment_plan_table).where(
                academic_assessment_plan_table.c.tenant_id == tenant_id
            ).order_by(academic_assessment_plan_table.c.test_type)
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> AssessmentPlan:
        e = AssessmentPlan(
            id=AssessmentPlanId(row["id"]), tenant_id=row["tenant_id"], name=row["name"],
            test_type=row["test_type"], series=row["series"],
            max_total_score=row["max_total_score"], status=row["status"],
            source_type=row["source_type"], source_name=row["source_name"],
            publisher=row["publisher"], edition=row["edition"],
            source_reference=row["source_reference"], source_url=row["source_url"],
            retrieved_at=row["retrieved_at"], confidence=row["confidence"],
            owner_supplied=row["owner_supplied"],
            created_at=row["created_at"], created_by=row["created_by"],
            updated_at=row["updated_at"], updated_by=row["updated_by"],
        )
        e._version = row["version"]
        e._base_version = row["version"]
        return e


class SqlAlchemyAssessmentMappingRepository(_Scoped, AssessmentMappingRepository):
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        super().__init__(session, tenant_id, academic_assessment_mapping_table)

    def add(self, e: AssessmentMapping) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            academic_assessment_mapping_table.insert().values(
                id=str(e.id), school_id=self._tenant_id, tenant_id=e.tenant_id,
                plan_id=e.plan_id, section_id=e.section_id,
                display_order=e.display_order,
                created_at=e.created_at or now, created_by=e.created_by,
                updated_at=e.updated_at or now, updated_by=e.updated_by,
                version=e.version,
            )
        )

    def exists(self, tenant_id: str, plan_id: str, section_id: str) -> bool:
        row = self._session.execute(
            select(academic_assessment_mapping_table.c.id).where(
                academic_assessment_mapping_table.c.tenant_id == tenant_id,
                academic_assessment_mapping_table.c.plan_id == plan_id,
                academic_assessment_mapping_table.c.section_id == section_id,
            ).limit(1)
        ).first()
        return row is not None

    def list_by_tenant(self, tenant_id: str) -> list[AssessmentMapping]:
        rows = self._session.execute(
            select(academic_assessment_mapping_table).where(
                academic_assessment_mapping_table.c.tenant_id == tenant_id
            )
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> AssessmentMapping:
        e = AssessmentMapping(
            id=AssessmentMappingId(row["id"]), tenant_id=row["tenant_id"],
            plan_id=row["plan_id"], section_id=row["section_id"],
            display_order=row["display_order"],
            created_at=row["created_at"], created_by=row["created_by"],
            updated_at=row["updated_at"], updated_by=row["updated_by"],
        )
        e._version = row["version"]
        e._base_version = row["version"]
        return e
