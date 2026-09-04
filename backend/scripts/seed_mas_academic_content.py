"""EDUNOVA — MAS Academic Content Knowledge Base seed (GO — EXECUTE, 2026-08-20).

Idempotent, tenant-aware content ingestion for the MAS Academic Content KB
foundation. Reuses the existing ``book_source_books`` catalog (one physical
book per row) and the new ``academic_*`` tables. Source-derived input supplied
by the owner is identified as OWNER_SUPPLIED; unit ranges that are not in the
ratified source are left SOURCE_DATA_REQUIRED (never fabricated).

What is seeded (all additive; no student/enrollment/group/teacher/attendance/
finance/assessment-result data is touched):
* MAS Levels 1-12 (school-specific; distinct from Government Years).
* Age-group placeholders per MAS Level (SOURCE_DATA_REQUIRED — explicit open).
* Physical books for Family and Friends, Beehive, Grammar Friends (a distinct
  GRAMMAR_BOOK, never merged with Family and Friends), Edito, Les Loustics,
  Imagine (exact owner-supplied titles; Édito 11-12, Les Loustics 7-12 and
  Imagine 5-12 are NOT invented).
* Book -> MAS Level mappings (one physical book reused across levels; odd/even
  unit splits preserved for F&F and Beehive; CEFR tokens preserved for Edito;
  no CEFR<->numeric equivalence).
* Units + lessons for F&F and Beehive (known unit counts; source-derived lesson
  types). Units/lessons for Edito/Les Loustics/Imagine remain OPEN.
* Skills vocabulary (EN + FR canonical tokens).
* Assessment sections (series-configurable scoring) + test-catalog plans
  (Unit/Progress/Mid-Year/End-of-Year/Skills; Bilan + Mock DELF for French
  series) + plan->section mappings. Reuses the existing Assessment BC results.

Run:  python -m scripts.seed_mas_academic_content
Safe to re-run (idempotent).
"""
from __future__ import annotations

import sys
from datetime import date
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.base import Base  # noqa: F401 — registers all tables
from app.db.session import SessionLocal
from app.domains.academic_content.entities import (
    HALF_EVEN,
    HALF_FULL,
    HALF_ODD,
    OWNER_SUPPLIED,
    PUBLISHER_VERIFIED,
    SOURCE_DATA_REQUIRED,
    STATUS_ACTIVE,
    STATUS_OPEN,
    SUBJECT_EN,
    SUBJECT_FR,
    TEST_BILAN,
    TEST_END_YEAR,
    TEST_MID_YEAR,
    TEST_MOCK_DELF,
    TEST_PROGRESS,
    TEST_SKILLS,
    TEST_UNIT,
    AgeGroup,
    AcademicLesson,
    AcademicSkill,
    AcademicUnit,
    AssessmentMapping,
    AssessmentPlan,
    AssessmentSection,
    BookLevelMapping,
    MasLevel,
    SERIES_BEEHIVE,
    SERIES_EDITO,
    SERIES_FAMILY_AND_FRIENDS,
    SERIES_IMAGINE,
    SERIES_LES_LOUSTICS,
    SERIES_GRAMMAR_FRIENDS,
)
from app.infrastructure.persistence.academic_content.repositories import (
    SqlAlchemyAcademicLessonRepository,
    SqlAlchemyAcademicSkillRepository,
    SqlAlchemyAcademicUnitRepository,
    SqlAlchemyAssessmentMappingRepository,
    SqlAlchemyAssessmentPlanRepository,
    SqlAlchemyAssessmentSectionRepository,
    SqlAlchemyBookLevelMappingRepository,
    SqlAlchemyMasLevelRepository,
    SqlAlchemyAgeGroupRepository,
)
from app.domains.program.entities.books import BookSourceBook
from app.infrastructure.persistence.program.book_repositories import (
    SqlAlchemyBookSourceBookRepository,
)
from app.models.school import School

DEMO_SCHOOL_CODE = "EDU001"
RETRIEVED = date(2026, 8, 20)

# Verified publishers (Act B research, 2026-08-20):
#   Family and Friends / Beehive -> Oxford University Press (verified OUP).
#   Les Loustics -> Hachette FLE (verified).
#   Edito / Imagine -> Didier (Didier FLE / Didier, RFI) -- VERIFIED Didier,
#       NOT Hachette. The Act A foundation assumed Hachette for all three FR
#       series; the Act B correction below fixes the attribution idempotently.
OLD_HACHETTE = "Hachette Français Langue Étrangère"
NEW_DIDIER = "Didier (Didier FLE / Didier, RFI)"
PUBLISHERS = {
    SERIES_FAMILY_AND_FRIENDS: "Oxford University Press",
    SERIES_BEEHIVE: "Oxford University Press",
    SERIES_GRAMMAR_FRIENDS: "Oxford University Press",
    SERIES_EDITO: NEW_DIDIER,
    SERIES_LES_LOUSTICS: OLD_HACHETTE,
    SERIES_IMAGINE: NEW_DIDIER,
}

# Book resource classification (V3 act). Grammar Friends is a GRAMMAR_BOOK and
# is kept distinct from Family and Friends (never merged).
RESOURCE_MAIN_COURSE_BOOK = "MAIN_COURSE_BOOK"
RESOURCE_WORKBOOK = "WORKBOOK"
RESOURCE_GRAMMAR_BOOK = "GRAMMAR_BOOK"

# Imagine granular CEFR (V3 act — NOT generalized to other series).
IMAGINE_CEFR = {1: "A1.1", 2: "A1.2", 3: "A2.1", 4: "A2.2"}

# Verified publisher / series homepages (Act B research) used to enrich
# provenance source_url on the authoritative book + series-bearing KB tables.
SERIES_SOURCE_URL = {
    SERIES_FAMILY_AND_FRIENDS: "https://elt.oup.com/student/familyandfriends/",
    SERIES_BEEHIVE: "https://elt.oup.com/student/beehive",
    SERIES_LES_LOUSTICS: "https://www.hachettefle.com/livres-collections-les-loustics/",
    SERIES_EDITO: "https://didierfle.com/categorie-produit/collections/edito/",
    SERIES_IMAGINE: "https://didierfle.com/categorie-produit/collections/imagine/",
}

FNF_LESSON_TYPES = [
    ("WORDS", "Words"),
    ("GRAMMAR", "Grammar"),
    ("WORDS_IN_CONTEXT", "Words in Context / Song"),
    ("PHONICS", "Phonics"),
    ("SKILLS_READING", "Skills Time! Reading"),
    ("SKILLS_LS_WRITING", "Skills Time! Listening, Speaking, Writing"),
]
BEEHIVE_LESSON_TYPES = [
    ("VOCAB_GRAMMAR_1", "Vocabulary & Grammar 1"),
    ("VOCAB_GRAMMAR_2", "Vocabulary & Grammar 2"),
    ("READING", "Reading"),
    ("LISTENING_SPEAKING", "Listening & Speaking"),
    ("WRITING", "Writing"),
    ("GLOBAL_SKILLS", "Global Skills / Team Up!"),
]

ASSESS_SECTIONS = {
    SERIES_FAMILY_AND_FRIENDS: [
        ("VOCABULARY", "Vocabulary", 5),
        ("GRAMMAR", "Grammar", 5),
        ("PHONICS", "Phonics/Spelling", 5),
        ("READING_WRITING", "Reading/Writing", 5),
    ],
    SERIES_BEEHIVE: [
        ("VOCABULARY", "Vocabulary", 5),
        ("GRAMMAR", "Grammar", 5),
        ("READING_WRITING", "Reading/Writing", 5),
        ("LISTENING", "Listening", 5),
    ],
    SERIES_LES_LOUSTICS: [
        ("CO", "Compréhension de l'oral", 5),
        ("PO", "Production orale", 5),
        ("CE", "Compréhension des écrits", 5),
        ("PE", "Production écrite", 5),
    ],
    SERIES_EDITO: [
        ("CO", "Compréhension de l'oral", 10),
        ("CE", "Compréhension des écrits", 10),
        ("PE", "Production écrite", 10),
        ("PO", "Production orale", 10),
    ],
    SERIES_IMAGINE: [
        ("CO", "Compréhension de l'oral", 10),
        ("CE", "Compréhension des écrits", 10),
        ("PE", "Production écrite", 10),
        ("PO", "Production orale", 10),
    ],
}


def _tenant(session: Session) -> str:
    school = session.query(School).filter_by(code=DEMO_SCHOOL_CODE).first()
    if school is None:
        raise RuntimeError(f"Demo school '{DEMO_SCHOOL_CODE}' not found")
    return str(school.id)


def _prov(series: str, confidence: str = OWNER_SUPPLIED, owner_supplied: bool = True) -> dict:
    return dict(
        source_type="OWNER",
        source_name="MAS Academic Content KB",
        publisher=PUBLISHERS.get(series),
        retrieved_at=RETRIEVED,
        confidence=confidence,
        owner_supplied=owner_supplied,
    )


def _assess_conf(series: str) -> tuple[str, bool]:
    # Didier publishes the verified Bilan / Mock DELF test structure for Edito
    # and Imagine — those blueprints are PUBLISHER_VERIFIED, not owner-supplied.
    # Other series test blueprints are OWNER_SUPPLIED.
    if series in (SERIES_EDITO, SERIES_IMAGINE):
        return PUBLISHER_VERIFIED, False
    return OWNER_SUPPLIED, True


# ---- resolvers (idempotent; return existing/new id) -------------------------

def _mas_level_id(session, tenant_id, number):
    repo = SqlAlchemyMasLevelRepository(session, tenant_id)
    if repo.exists_number(tenant_id, number):
        for ml in repo.list_by_tenant(tenant_id):
            if ml.mas_level_number == number:
                return str(ml.id)
    ml = MasLevel.create(
        tenant_id=tenant_id, mas_level_number=number, code=f"MAS-{number}",
        name=f"MAS Level {number}", status=STATUS_ACTIVE, **_prov(SERIES_FAMILY_AND_FRIENDS),
    )
    repo.add(ml)
    return str(ml.id)


def _source_book_id(session, tenant_id, title, publisher_ref, resource_type=None, cefr=None):
    repo = SqlAlchemyBookSourceBookRepository(session, tenant_id)
    existing = None
    if repo.exists_identity(tenant_id, title, publisher_ref):
        for b in repo.list_by_tenant(tenant_id):
            if b.title == title and (b.publisher_ref or "") == (publisher_ref or ""):
                existing = b
                break
    if existing is not None:
        # Idempotent backfill of classification (only when missing/different).
        if existing.resource_type != resource_type or existing.cefr != cefr:
            existing.apply_update({"resource_type": resource_type, "cefr": cefr})
            repo.update(existing)
        return str(existing.id)
    b = BookSourceBook.create(
        tenant_id=tenant_id, title=title, publisher_ref=publisher_ref,
        resource_type=resource_type, cefr=cefr,
    )
    repo.add(b)
    return str(b.id)


def _book_level_mapping(session, tenant_id, source_book_id, mas_level_id, series,
                        subject_token, half, unit_range, display_order):
    repo = SqlAlchemyBookLevelMappingRepository(session, tenant_id)
    if repo.exists(tenant_id, source_book_id, mas_level_id, half):
        return
    unit_start, unit_end = unit_range if unit_range else (None, None)
    confidence = OWNER_SUPPLIED if unit_range else SOURCE_DATA_REQUIRED
    owner = bool(unit_range)
    m = BookLevelMapping.create(
        tenant_id=tenant_id, source_book_id=source_book_id, mas_level_id=mas_level_id,
        series=series, subject_token=subject_token, unit_start=unit_start,
        unit_end=unit_end, half=half, display_order=display_order,
        status=STATUS_ACTIVE,
        **_prov(series, confidence=confidence, owner_supplied=owner),
    )
    repo.add(m)


def _unit_id(session, tenant_id, source_book_id, unit_number, series):
    repo = SqlAlchemyAcademicUnitRepository(session, tenant_id)
    if repo.exists(tenant_id, source_book_id, unit_number):
        for u in repo.list_by_book(tenant_id, source_book_id):
            if u.unit_number == unit_number:
                return str(u.id)
    u = AcademicUnit.create(
        tenant_id=tenant_id, source_book_id=source_book_id, unit_number=unit_number,
        code=f"U{unit_number}", title=None, display_order=unit_number,
        status=STATUS_ACTIVE,
        **_prov(series, confidence=SOURCE_DATA_REQUIRED, owner_supplied=False),
    )
    repo.add(u)
    return str(u.id)


def _lesson(session, tenant_id, unit_id, lesson_number, lesson_type, label, series):
    repo = SqlAlchemyAcademicLessonRepository(session, tenant_id)
    if repo.exists(tenant_id, unit_id, lesson_number):
        return
    les = AcademicLesson.create(
        tenant_id=tenant_id, unit_id=unit_id, lesson_number=lesson_number,
        code=f"L{lesson_number}", lesson_type=lesson_type, title=label,
        display_order=lesson_number, status=STATUS_ACTIVE,
        **_prov(series),
    )
    repo.add(les)


def _skill(session, tenant_id, code, name, subject_token):
    repo = SqlAlchemyAcademicSkillRepository(session, tenant_id)
    if repo.exists(tenant_id, subject_token, code):
        return
    s = AcademicSkill.create(
        tenant_id=tenant_id, code=code, name=name, subject_token=subject_token,
        status=STATUS_ACTIVE, **_prov(SERIES_FAMILY_AND_FRIENDS),
    )
    repo.add(s)


def _assess_section_id(session, tenant_id, series, section_code, label, max_score):
    repo = SqlAlchemyAssessmentSectionRepository(session, tenant_id)
    if repo.exists(tenant_id, series, section_code):
        for sec in repo.list_by_tenant(tenant_id):
            if sec.series == series and sec.section_code == section_code:
                return str(sec.id)
    sec = AssessmentSection.create(
        tenant_id=tenant_id, series=series, section_code=section_code, label=label,
        max_score=Decimal(max_score), display_order=1, status=STATUS_ACTIVE,
        **_prov(series, *_assess_conf(series)),
    )
    repo.add(sec)
    return str(sec.id)


def _assess_plan_id(session, tenant_id, name, test_type, series, max_total):
    repo = SqlAlchemyAssessmentPlanRepository(session, tenant_id)
    if repo.exists(tenant_id, test_type, series):
        for p in repo.list_by_tenant(tenant_id):
            if p.test_type == test_type and p.series == series:
                return str(p.id)
    p = AssessmentPlan.create(
        tenant_id=tenant_id, name=name, test_type=test_type, series=series,
        max_total_score=Decimal(max_total), status=STATUS_ACTIVE,
        **_prov(series, *_assess_conf(series)),
    )
    repo.add(p)
    return str(p.id)


def _assess_mapping(session, tenant_id, plan_id, section_id, order):
    repo = SqlAlchemyAssessmentMappingRepository(session, tenant_id)
    if repo.exists(tenant_id, plan_id, section_id):
        return
    repo.add(AssessmentMapping.create(
        tenant_id=tenant_id, plan_id=plan_id, section_id=section_id,
        display_order=order,
    ))


def _correct_provenance(session, tenant_id):
    """Idempotent Act B provenance correction (source-verified).

    Fixes the publisher attribution for Edito / Imagine (verified Didier, not
    Hachette) on the authoritative book catalog and the series-bearing KB
    tables, and enriches provenance with the verified publisher source URL.
    Re-running is a no-op once rows already carry the corrected values. This
    corrects a foundation-era assumption without altering schema, counts, or
    any student/group/enrollment data.
    """
    # 1) Book catalog: publisher_ref only (book_source_books has no source_url).
    session.execute(
        text(
            "UPDATE book_source_books SET publisher_ref = :pub "
            "WHERE tenant_id = :tid AND (title LIKE :e OR title LIKE :i)"
        ),
        {"pub": NEW_DIDIER, "tid": tenant_id, "e": "Édito%", "i": "Imagine%"},
    )
    # 2) Series-bearing KB tables: correct publisher + set source_url.
    for series, url in SERIES_SOURCE_URL.items():
        pub = PUBLISHERS[series]
        for table in (
            "academic_book_level",
            "academic_assessment_section",
            "academic_assessment_plan",
        ):
            session.execute(
                text(
                    f"UPDATE {table} SET publisher = :pub, source_url = :url "
                    f"WHERE tenant_id = :tid AND series = :series"
                ),
                {"pub": pub, "url": url, "tid": tenant_id, "series": series},
            )
        # Didier (Edito / Imagine) assessment blueprints are publisher-verified
        # (Didier publishes the Bilan / Mock DELF test structure) — never
        # owner-supplied. Correct existing rows idempotently. Academic book
        # level rows are intentionally left SOURCE_DATA_REQUIRED (no unit map).
        if series in (SERIES_EDITO, SERIES_IMAGINE):
            for table in ("academic_assessment_section", "academic_assessment_plan"):
                session.execute(
                    text(
                        f"UPDATE {table} SET confidence = :conf, owner_supplied = :os "
                        f"WHERE tenant_id = :tid AND series = :series"
                    ),
                    {"conf": PUBLISHER_VERIFIED, "os": False, "tid": tenant_id, "series": series},
                )


# ---- series book specs -------------------------------------------------------

def _fnf_books():
    specs = []
    specs.append(("Family and Friends Starter Class Book", "Class Book", None, None, RESOURCE_MAIN_COURSE_BOOK, None))
    specs.append(("Family and Friends Starter Workbook", "Workbook", None, None, RESOURCE_WORKBOOK, None))
    for t in range(1, 7):
        specs.append((f"Family and Friends {t} Class Book", "Class Book", t, True, RESOURCE_MAIN_COURSE_BOOK, None))
        specs.append((f"Family and Friends {t} Workbook", "Workbook", t, False, RESOURCE_WORKBOOK, None))
    return specs


def _bee_hive_books():
    specs = []
    specs.append(("Beehive Starter Student Book", "Student Book", None, None, RESOURCE_MAIN_COURSE_BOOK, None))
    specs.append(("Beehive Starter Workbook", "Workbook", None, None, RESOURCE_WORKBOOK, None))
    for t in range(1, 7):
        specs.append((f"Beehive {t} Student Book", "Student Book", t, True, RESOURCE_MAIN_COURSE_BOOK, None))
        specs.append((f"Beehive {t} Workbook", "Workbook", t, False, RESOURCE_WORKBOOK, None))
    return specs


def _edito_books():
    out = []
    for cefr, mas_start in [("A1", 1), ("A2", 3), ("B1", 5), ("B2", 7), ("C1", 9)]:
        out.append((f"Édito {cefr} Livre de l'élève", "Livre de l'élève", mas_start, True, RESOURCE_MAIN_COURSE_BOOK, cefr))
        out.append((f"Édito {cefr} Cahier d'activités", "Cahier d'activités", mas_start, False, RESOURCE_WORKBOOK, cefr))
    return out


def _les_loustics_books():
    out = []
    for t in range(1, 7):
        out.append((f"Les Loustics {t} Livre de l'élève", "Livre de l'élève", t, True, RESOURCE_MAIN_COURSE_BOOK, None))
        out.append((f"Les Loustics {t} Cahier d'activités", "Cahier d'activités", t, False, RESOURCE_WORKBOOK, None))
    return out


def _imagine_books():
    out = []
    for t in range(1, 5):
        out.append((f"Imagine {t} Livre de l'élève", "Livre de l'élève", t, True, RESOURCE_MAIN_COURSE_BOOK, IMAGINE_CEFR[t]))
        out.append((f"Imagine {t} Cahier d'activités", "Cahier d'activités", t, False, RESOURCE_WORKBOOK, IMAGINE_CEFR[t]))
    return out


def _grammar_friends_books():
    # Grammar Friends is a GRAMMAR_BOOK, kept distinct from Family and Friends.
    # Only the Student's Book is published (no companion workbook in the act).
    specs = []
    for t in range(1, 7):
        specs.append((f"Grammar Friends {t} Student's Book", "Student's Book", t, True, RESOURCE_GRAMMAR_BOOK, None))
    return specs


def _seed_books_and_mappings(session, tenant_id, series, subject_token, specs,
                             mas_for_tier, unit_ranges, seed_units):
    lesson_types = FNF_LESSON_TYPES if series == SERIES_FAMILY_AND_FRIENDS else (
        BEEHIVE_LESSON_TYPES if series == SERIES_BEEHIVE else [])
    for title, _btype, tier, is_primary, resource_type, cefr in specs:
        sb_id = _source_book_id(session, tenant_id, title, PUBLISHERS[series],
                                resource_type=resource_type, cefr=cefr)
        if tier is None:
            continue  # Starter books: no MAS mapping (OPEN)
        mas_pair = mas_for_tier(tier)
        for mas_number in mas_pair:
            mas_id = _mas_level_id(session, tenant_id, mas_number)
            if len(mas_pair) == 2:
                half = HALF_ODD if mas_number == mas_pair[0] else HALF_EVEN
            else:
                half = HALF_FULL
            unit_range = unit_ranges.get(half) if unit_ranges else None
            _book_level_mapping(
                session, tenant_id, sb_id, mas_id, series, subject_token, half, unit_range,
                display_order=mas_number,
            )
        if seed_units and is_primary:
            unit_count = 15 if series in (SERIES_FAMILY_AND_FRIENDS, SERIES_GRAMMAR_FRIENDS) else 10
            for un in range(1, unit_count + 1):
                uid = _unit_id(session, tenant_id, sb_id, un, series)
                for li, (ltype, llabel) in enumerate(lesson_types, start=1):
                    _lesson(session, tenant_id, uid, li, ltype, llabel, series)


def _seed_age_groups(session, tenant_id):
    repo = SqlAlchemyAgeGroupRepository(session, tenant_id)
    for n in range(1, 13):
        mid = _mas_level_id(session, tenant_id, n)
        if repo.exists_for_level(tenant_id, mid):
            continue
        repo.add(AgeGroup.create(
            tenant_id=tenant_id, mas_level_id=mid, status=STATUS_OPEN,
            **_prov(SERIES_FAMILY_AND_FRIENDS, confidence=SOURCE_DATA_REQUIRED, owner_supplied=False),
        ))


def _seed_skills(session, tenant_id):
    for code, name in [
        ("VOCABULARY", "Vocabulary"), ("GRAMMAR", "Grammar"), ("PHONICS", "Phonics"),
        ("READING", "Reading"), ("LISTENING", "Listening"), ("SPEAKING", "Speaking"),
        ("WRITING", "Writing"),
    ]:
        _skill(session, tenant_id, code, name, SUBJECT_EN)
    for code, name in [
        ("CO", "Compréhension de l'oral"), ("CE", "Compréhension des écrits"),
        ("PO", "Production orale"), ("PE", "Production écrite"),
    ]:
        _skill(session, tenant_id, code, name, SUBJECT_FR)


def _seed_assessment(session, tenant_id):
    for series, sections in ASSESS_SECTIONS.items():
        sec_ids = []
        total = 0
        for order, (code, label, max_score) in enumerate(sections, start=1):
            sec_ids.append(_assess_section_id(session, tenant_id, series, code, label, max_score))
            total += max_score
        test_types = [
            (TEST_UNIT, "Unit Test"), (TEST_PROGRESS, "Progress Test"),
            (TEST_MID_YEAR, "Mid-Year Exam"), (TEST_END_YEAR, "End-of-Year Test"),
            (TEST_SKILLS, "Skills Test"),
        ]
        if series in (SERIES_EDITO, SERIES_LES_LOUSTICS, SERIES_IMAGINE):
            test_types += [(TEST_BILAN, "Bilan / Evaluation"), (TEST_MOCK_DELF, "Mock DELF")]
        for test_type, name in test_types:
            pid = _assess_plan_id(session, tenant_id, name, test_type, series, total)
            for order, sid in enumerate(sec_ids, start=1):
                _assess_mapping(session, tenant_id, pid, sid, order)


def seed(session: Session, tenant_id: str) -> None:
    print(f"Tenant: {tenant_id}")

    # Act B: source-verified provenance correction (idempotent). Runs before
    # book seeding so _source_book_id resolves corrected publisher_ref rows.
    _correct_provenance(session, tenant_id)
    session.commit()
    print("Provenance correction applied (Edito/Imagine -> Didier; source URLs).")

    for n in range(1, 13):
        _mas_level_id(session, tenant_id, n)
    session.commit()
    print("MAS Levels 1-12 ensured.")

    _seed_age_groups(session, tenant_id)
    session.commit()
    print("Age groups ensured (OPEN / SOURCE_DATA_REQUIRED).")

    # Family and Friends + Beehive: known unit counts -> seed units+lessons.
    _seed_books_and_mappings(
        session, tenant_id, SERIES_FAMILY_AND_FRIENDS, SUBJECT_EN, _fnf_books(),
        mas_for_tier=lambda t: (2 * t - 1, 2 * t),
        unit_ranges={HALF_ODD: (1, 7), HALF_EVEN: (8, 15)}, seed_units=True,
    )
    _seed_books_and_mappings(
        session, tenant_id, SERIES_BEEHIVE, SUBJECT_EN, _bee_hive_books(),
        mas_for_tier=lambda t: (2 * t - 1, 2 * t),
        unit_ranges={HALF_ODD: (1, 5), HALF_EVEN: (6, 10)}, seed_units=True,
    )
    # Grammar Friends: GRAMMAR_BOOK, distinct from Family and Friends. Same
    # tier->level mapping and 15-unit structure as F&F (units only; lesson
    # types not in the verified source -> no lessons invented).
    _seed_books_and_mappings(
        session, tenant_id, SERIES_GRAMMAR_FRIENDS, SUBJECT_EN, _grammar_friends_books(),
        mas_for_tier=lambda t: (2 * t - 1, 2 * t),
        unit_ranges={HALF_ODD: (1, 7), HALF_EVEN: (8, 15)}, seed_units=True,
    )
    # Edito / Les Loustics / Imagine: unit counts unknown -> no units/lessons.
    _seed_books_and_mappings(
        session, tenant_id, SERIES_EDITO, SUBJECT_FR, _edito_books(),
        mas_for_tier=lambda s: (s, s + 1), unit_ranges=None, seed_units=False,
    )
    _seed_books_and_mappings(
        session, tenant_id, SERIES_LES_LOUSTICS, SUBJECT_FR, _les_loustics_books(),
        mas_for_tier=lambda t: (t,), unit_ranges=None, seed_units=False,
    )
    _seed_books_and_mappings(
        session, tenant_id, SERIES_IMAGINE, SUBJECT_FR, _imagine_books(),
        mas_for_tier=lambda t: (t,), unit_ranges=None, seed_units=False,
    )
    session.commit()
    print("Books + MAS-Level mappings ensured (one physical book, many levels).")

    _seed_skills(session, tenant_id)
    session.commit()
    print("Skills vocabulary ensured (EN + FR).")

    _seed_assessment(session, tenant_id)
    session.commit()
    print("Assessment sections / plans / mappings ensured (series-configurable).")

    print("✅ MAS Academic Content KB seed complete (idempotent).")


def main() -> None:
    session: Session = SessionLocal()
    try:
        tenant_id = _tenant(session)
        seed(session, tenant_id)
    except Exception as exc:  # pragma: no cover
        session.rollback()
        print(f"❌ MAS content seed failed: {exc}", file=sys.stderr)
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
