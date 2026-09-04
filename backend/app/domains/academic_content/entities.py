"""MAS Academic Content Knowledge Base — domain entities (foundation).

Reuses the Books domain pattern: tenant-scoped aggregates carrying audit
(created/updated/version) and full provenance columns. MAS Levels are a
distinct, school-specific progression and are NEVER equated with Government
School Years, CEFR levels, or publisher series levels (ADR/ratified design).

Provenance fields (every tenant-owned content record):
    source_type, source_name, publisher, edition, source_reference,
    source_url, retrieved_at, confidence, owner_supplied.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from app.domains.academic_content.exceptions import InvalidAcademicContentError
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
from app.domains.shared.aggregate_root import AggregateRoot

# Provenance confidence vocabulary (used by seeds + ingestion).
OWNER_SUPPLIED = "OWNER_SUPPLIED"
EXTERNAL_SOURCE_VERIFIED = "EXTERNAL_SOURCE_VERIFIED"
SOURCE_DATA_REQUIRED = "SOURCE_DATA_REQUIRED"
PUBLISHER_VERIFIED = "PUBLISHER_VERIFIED"
PARTIALLY_VERIFIED = "PARTIALLY_VERIFIED"

# MAS Level number bounds (school-specific 1-12 progression).
MAS_LEVEL_MIN = 1
MAS_LEVEL_MAX = 12

# Series vocabulary (source-derived; not a generic equivalence).
SERIES_FAMILY_AND_FRIENDS = "FAMILY_AND_FRIENDS"
SERIES_BEEHIVE = "BEEHIVE"
SERIES_EDITO = "EDITO"
SERIES_LES_LOUSTICS = "LES_LOUSTICS"
SERIES_IMAGINE = "IMAGINE"
SERIES_GRAMMAR_FRIENDS = "GRAMMAR_FRIENDS"

# Book/level mapping "half" (split-book semantics).
HALF_ODD = "ODD"
HALF_EVEN = "EVEN"
HALF_FULL = "FULL"

# Subject tokens (canonical, reused from Subject domain).
SUBJECT_EN = "EN"
SUBJECT_FR = "FR"
SUBJECT_AR = "AR"

# Test catalog (assessment plan test_type).
TEST_UNIT = "UNIT_TEST"
TEST_PROGRESS = "PROGRESS_TEST"
TEST_SKILLS = "SKILLS_TEST"
TEST_MID_YEAR = "MID_YEAR_EXAM"
TEST_END_YEAR = "END_OF_YEAR_TEST"
TEST_MOCK_DELF = "MOCK_DELF"
TEST_BILAN = "BILAN"

STATUS_ACTIVE = "ACTIVE"
STATUS_OPEN = "OPEN"
STATUS_DRAFT = "DRAFT"


@dataclass(kw_only=True)
class MasLevel(AggregateRoot[MasLevelId]):
    """School-specific MAS Level 1-12 reference (distinct from Government Year)."""

    tenant_id: str
    mas_level_number: int
    code: str
    name: str
    status: str = STATUS_ACTIVE
    source_type: str | None = None
    source_name: str | None = None
    publisher: str | None = None
    edition: str | None = None
    source_reference: str | None = None
    source_url: str | None = None
    retrieved_at: date | None = None
    confidence: str = OWNER_SUPPLIED
    owner_supplied: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    def __post_init__(self) -> None:
        if not (MAS_LEVEL_MIN <= self.mas_level_number <= MAS_LEVEL_MAX):
            raise InvalidAcademicContentError(
                f"MAS level number must be {MAS_LEVEL_MIN}..{MAS_LEVEL_MAX}"
            )
        if not self.code or len(self.code) > 20:
            raise InvalidAcademicContentError("MAS level code must be 1..20 chars")

    @staticmethod
    def create(
        *, tenant_id: str, mas_level_number: int, code: str, name: str,
        status: str = STATUS_ACTIVE, source_type: str | None = None,
        source_name: str | None = None, publisher: str | None = None,
        edition: str | None = None, source_reference: str | None = None,
        source_url: str | None = None, retrieved_at: date | None = None,
        confidence: str = OWNER_SUPPLIED, owner_supplied: bool = True,
        mas_level_id: MasLevelId | None = None,
    ) -> MasLevel:
        return MasLevel(
            id=mas_level_id or MasLevelId(str(uuid.uuid4())),
            tenant_id=tenant_id, mas_level_number=mas_level_number, code=code,
            name=name, status=status, source_type=source_type,
            source_name=source_name, publisher=publisher, edition=edition,
            source_reference=source_reference, source_url=source_url,
            retrieved_at=retrieved_at, confidence=confidence,
            owner_supplied=owner_supplied,
        )


@dataclass(kw_only=True)
class AgeGroup(AggregateRoot[AgeGroupId]):
    """Age/audience metadata kept SEPARATE from student age / government year."""

    tenant_id: str
    mas_level_id: str
    recommended_age_min: int | None = None
    recommended_age_max: int | None = None
    source_target_audience: str | None = None
    status: str = STATUS_OPEN
    source_type: str | None = None
    source_name: str | None = None
    publisher: str | None = None
    edition: str | None = None
    source_reference: str | None = None
    source_url: str | None = None
    retrieved_at: date | None = None
    confidence: str = SOURCE_DATA_REQUIRED
    owner_supplied: bool = False
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def create(
        *, tenant_id: str, mas_level_id: str, recommended_age_min: int | None = None,
        recommended_age_max: int | None = None, source_target_audience: str | None = None,
        status: str = STATUS_OPEN, source_type: str | None = None,
        source_name: str | None = None, publisher: str | None = None,
        edition: str | None = None, source_reference: str | None = None,
        source_url: str | None = None, retrieved_at: date | None = None,
        confidence: str = SOURCE_DATA_REQUIRED, owner_supplied: bool = False,
        age_group_id: AgeGroupId | None = None,
    ) -> AgeGroup:
        return AgeGroup(
            id=age_group_id or AgeGroupId(str(uuid.uuid4())),
            tenant_id=tenant_id, mas_level_id=mas_level_id,
            recommended_age_min=recommended_age_min,
            recommended_age_max=recommended_age_max,
            source_target_audience=source_target_audience, status=status,
            source_type=source_type, source_name=source_name, publisher=publisher,
            edition=edition, source_reference=source_reference,
            source_url=source_url, retrieved_at=retrieved_at,
            confidence=confidence, owner_supplied=owner_supplied,
        )


@dataclass(kw_only=True)
class BookLevelMapping(AggregateRoot[BookLevelMappingId]):
    """One physical book reused across many MAS Levels (no duplicate book).

    unit_start/unit_end encode the split-book half (F&F odd 1-7 / even 8-15,
    Beehive odd 1-5 / even 6-10); null + HALF_FULL means unit range is
    SOURCE_DATA_REQUIRED.
    """

    tenant_id: str
    source_book_id: str
    mas_level_id: str
    series: str
    subject_token: str | None = None
    unit_start: int | None = None
    unit_end: int | None = None
    half: str | None = None
    display_order: int = 1
    status: str = STATUS_ACTIVE
    source_type: str | None = None
    source_name: str | None = None
    publisher: str | None = None
    edition: str | None = None
    source_reference: str | None = None
    source_url: str | None = None
    retrieved_at: date | None = None
    confidence: str = OWNER_SUPPLIED
    owner_supplied: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def create(
        *, tenant_id: str, source_book_id: str, mas_level_id: str, series: str,
        subject_token: str | None = None, unit_start: int | None = None,
        unit_end: int | None = None, half: str | None = None,
        display_order: int = 1, status: str = STATUS_ACTIVE,
        source_type: str | None = None, source_name: str | None = None,
        publisher: str | None = None, edition: str | None = None,
        source_reference: str | None = None, source_url: str | None = None,
        retrieved_at: date | None = None,
        confidence: str = OWNER_SUPPLIED, owner_supplied: bool = True,
        book_level_mapping_id: BookLevelMappingId | None = None,
    ) -> BookLevelMapping:
        return BookLevelMapping(
            id=book_level_mapping_id or BookLevelMappingId(str(uuid.uuid4())),
            tenant_id=tenant_id, source_book_id=source_book_id,
            mas_level_id=mas_level_id, series=series, subject_token=subject_token,
            unit_start=unit_start, unit_end=unit_end, half=half,
            display_order=display_order, status=status,
            source_type=source_type, source_name=source_name, publisher=publisher,
            edition=edition, source_reference=source_reference,
            source_url=source_url, retrieved_at=retrieved_at,
            confidence=confidence, owner_supplied=owner_supplied,
        )


@dataclass(kw_only=True)
class AcademicUnit(AggregateRoot[AcademicUnitId]):
    """A Unit within a physical book. Title is source-derived or null."""

    tenant_id: str
    source_book_id: str
    unit_number: int
    code: str
    title: str | None = None
    display_order: int = 1
    status: str = STATUS_ACTIVE
    source_type: str | None = None
    source_name: str | None = None
    publisher: str | None = None
    edition: str | None = None
    source_reference: str | None = None
    source_url: str | None = None
    retrieved_at: date | None = None
    confidence: str = OWNER_SUPPLIED
    owner_supplied: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def create(
        *, tenant_id: str, source_book_id: str, unit_number: int, code: str,
        title: str | None = None, display_order: int = 1,
        status: str = STATUS_ACTIVE, source_type: str | None = None,
        source_name: str | None = None, publisher: str | None = None,
        edition: str | None = None, source_reference: str | None = None,
        source_url: str | None = None, retrieved_at: date | None = None,
        confidence: str = OWNER_SUPPLIED, owner_supplied: bool = True,
        unit_id: AcademicUnitId | None = None,
    ) -> AcademicUnit:
        return AcademicUnit(
            id=unit_id or AcademicUnitId(str(uuid.uuid4())),
            tenant_id=tenant_id, source_book_id=source_book_id,
            unit_number=unit_number, code=code, title=title,
            display_order=display_order, status=status,
            source_type=source_type, source_name=source_name, publisher=publisher,
            edition=edition, source_reference=source_reference,
            source_url=source_url, retrieved_at=retrieved_at,
            confidence=confidence, owner_supplied=owner_supplied,
        )


@dataclass(kw_only=True)
class AcademicLesson(AggregateRoot[AcademicLessonId]):
    """A Lesson within a Unit. lesson_type is source-derived per series."""

    tenant_id: str
    unit_id: str
    lesson_number: int
    code: str
    title: str | None = None
    lesson_type: str
    display_order: int = 1
    status: str = STATUS_ACTIVE
    source_type: str | None = None
    source_name: str | None = None
    publisher: str | None = None
    edition: str | None = None
    source_reference: str | None = None
    source_url: str | None = None
    retrieved_at: date | None = None
    confidence: str = OWNER_SUPPLIED
    owner_supplied: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def create(
        *, tenant_id: str, unit_id: str, lesson_number: int, code: str,
        lesson_type: str, title: str | None = None, display_order: int = 1,
        status: str = STATUS_ACTIVE, source_type: str | None = None,
        source_name: str | None = None, publisher: str | None = None,
        edition: str | None = None, source_reference: str | None = None,
        source_url: str | None = None, retrieved_at: date | None = None,
        confidence: str = OWNER_SUPPLIED, owner_supplied: bool = True,
        lesson_id: AcademicLessonId | None = None,
    ) -> AcademicLesson:
        return AcademicLesson(
            id=lesson_id or AcademicLessonId(str(uuid.uuid4())),
            tenant_id=tenant_id, unit_id=unit_id, lesson_number=lesson_number,
            code=code, title=title, lesson_type=lesson_type,
            display_order=display_order, status=status,
            source_type=source_type, source_name=source_name, publisher=publisher,
            edition=edition, source_reference=source_reference,
            source_url=source_url, retrieved_at=retrieved_at,
            confidence=confidence, owner_supplied=owner_supplied,
        )


@dataclass(kw_only=True)
class AcademicSkill(AggregateRoot[AcademicSkillId]):
    """Reusable skill vocabulary, tagged by subject token (EN/FR/AR)."""

    tenant_id: str
    code: str
    name: str
    subject_token: str
    description: str | None = None
    status: str = STATUS_ACTIVE
    source_type: str | None = None
    source_name: str | None = None
    publisher: str | None = None
    edition: str | None = None
    source_reference: str | None = None
    source_url: str | None = None
    retrieved_at: date | None = None
    confidence: str = OWNER_SUPPLIED
    owner_supplied: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def create(
        *, tenant_id: str, code: str, name: str, subject_token: str,
        description: str | None = None, status: str = STATUS_ACTIVE,
        source_type: str | None = None, source_name: str | None = None,
        publisher: str | None = None, edition: str | None = None,
        source_reference: str | None = None, source_url: str | None = None,
        retrieved_at: date | None = None,
        confidence: str = OWNER_SUPPLIED, owner_supplied: bool = True,
        skill_id: AcademicSkillId | None = None,
    ) -> AcademicSkill:
        return AcademicSkill(
            id=skill_id or AcademicSkillId(str(uuid.uuid4())),
            tenant_id=tenant_id, code=code, name=name, subject_token=subject_token,
            description=description, status=status,
            source_type=source_type, source_name=source_name, publisher=publisher,
            edition=edition, source_reference=source_reference,
            source_url=source_url, retrieved_at=retrieved_at,
            confidence=confidence, owner_supplied=owner_supplied,
        )


@dataclass(kw_only=True)
class LearningObjective(AggregateRoot[LearningObjectiveId]):
    """Learning objective; description may be null (SOURCE_DATA_REQUIRED)."""

    tenant_id: str
    unit_id: str | None = None
    lesson_id: str | None = None
    skill_id: str | None = None
    description: str | None = None
    status: str = SOURCE_DATA_REQUIRED
    source_type: str | None = None
    source_name: str | None = None
    publisher: str | None = None
    edition: str | None = None
    source_reference: str | None = None
    source_url: str | None = None
    retrieved_at: date | None = None
    confidence: str = SOURCE_DATA_REQUIRED
    owner_supplied: bool = False
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def create(
        *, tenant_id: str, unit_id: str | None = None, lesson_id: str | None = None,
        skill_id: str | None = None, description: str | None = None,
        status: str = SOURCE_DATA_REQUIRED, confidence: str = SOURCE_DATA_REQUIRED,
        owner_supplied: bool = False, objective_id: LearningObjectiveId | None = None,
    ) -> LearningObjective:
        return LearningObjective(
            id=objective_id or LearningObjectiveId(str(uuid.uuid4())),
            tenant_id=tenant_id, unit_id=unit_id, lesson_id=lesson_id,
            skill_id=skill_id, description=description, status=status,
            confidence=confidence, owner_supplied=owner_supplied,
        )


@dataclass(kw_only=True)
class AssessmentSection(AggregateRoot[AssessmentSectionId]):
    """Per-section, series-configurable scoring (never a global /20 rule)."""

    tenant_id: str
    series: str
    section_code: str
    label: str
    max_score: Decimal
    display_order: int = 1
    status: str = STATUS_ACTIVE
    source_type: str | None = None
    source_name: str | None = None
    publisher: str | None = None
    edition: str | None = None
    source_reference: str | None = None
    source_url: str | None = None
    retrieved_at: date | None = None
    confidence: str = OWNER_SUPPLIED
    owner_supplied: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def create(
        *, tenant_id: str, series: str, section_code: str, label: str,
        max_score: Decimal, display_order: int = 1, status: str = STATUS_ACTIVE,
        source_type: str | None = None, source_name: str | None = None,
        publisher: str | None = None, edition: str | None = None,
        source_reference: str | None = None, source_url: str | None = None,
        retrieved_at: date | None = None,
        confidence: str = OWNER_SUPPLIED, owner_supplied: bool = True,
        section_id: AssessmentSectionId | None = None,
    ) -> AssessmentSection:
        return AssessmentSection(
            id=section_id or AssessmentSectionId(str(uuid.uuid4())),
            tenant_id=tenant_id, series=series, section_code=section_code,
            label=label, max_score=max_score, display_order=display_order,
            status=status, source_type=source_type, source_name=source_name,
            publisher=publisher, edition=edition,
            source_reference=source_reference, source_url=source_url,
            retrieved_at=retrieved_at, confidence=confidence,
            owner_supplied=owner_supplied,
        )


@dataclass(kw_only=True)
class AssessmentPlan(AggregateRoot[AssessmentPlanId]):
    """Assessment blueprint / test-catalog entry (reuses Assessment BC results)."""

    tenant_id: str
    name: str
    test_type: str
    series: str | None = None
    max_total_score: Decimal | None = None
    status: str = STATUS_ACTIVE
    source_type: str | None = None
    source_name: str | None = None
    publisher: str | None = None
    edition: str | None = None
    source_reference: str | None = None
    source_url: str | None = None
    retrieved_at: date | None = None
    confidence: str = OWNER_SUPPLIED
    owner_supplied: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def create(
        *, tenant_id: str, name: str, test_type: str, series: str | None = None,
        max_total_score: Decimal | None = None, status: str = STATUS_ACTIVE,
        source_type: str | None = None, source_name: str | None = None,
        publisher: str | None = None, edition: str | None = None,
        source_reference: str | None = None, source_url: str | None = None,
        retrieved_at: date | None = None,
        confidence: str = OWNER_SUPPLIED, owner_supplied: bool = True,
        plan_id: AssessmentPlanId | None = None,
    ) -> AssessmentPlan:
        return AssessmentPlan(
            id=plan_id or AssessmentPlanId(str(uuid.uuid4())),
            tenant_id=tenant_id, name=name, test_type=test_type, series=series,
            max_total_score=max_total_score, status=status,
            source_type=source_type, source_name=source_name, publisher=publisher,
            edition=edition, source_reference=source_reference,
            source_url=source_url, retrieved_at=retrieved_at,
            confidence=confidence, owner_supplied=owner_supplied,
        )


@dataclass(kw_only=True)
class AssessmentMapping(AggregateRoot[AssessmentMappingId]):
    """Plan -> section linkage (which sections compose a plan)."""

    tenant_id: str
    plan_id: str
    section_id: str
    display_order: int = 1
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def create(
        *, tenant_id: str, plan_id: str, section_id: str, display_order: int = 1,
        mapping_id: AssessmentMappingId | None = None,
    ) -> AssessmentMapping:
        return AssessmentMapping(
            id=mapping_id or AssessmentMappingId(str(uuid.uuid4())),
            tenant_id=tenant_id, plan_id=plan_id, section_id=section_id,
            display_order=display_order,
        )
