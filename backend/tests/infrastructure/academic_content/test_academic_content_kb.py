"""EDUNOVA MAS Academic Content KB — foundation behavior tests.

Builds the full chain on SQLite, runs the idempotent seed, and verifies the
ratified source-derived foundation (MAS 1-12, book reuse, odd/even unit
splits, CEFR preservation, lesson/unit ordering, series-specific assessment
scoring, assessment-result reuse, idempotency, tenant isolation, and that no
student/enrollment/group/government-year data is created).
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

from app.domains.academic_content.entities import (
    HALF_EVEN,
    HALF_ODD,
    OWNER_SUPPLIED,
    PUBLISHER_VERIFIED,
    SERIES_BEEHIVE,
    SERIES_EDITO,
    SERIES_FAMILY_AND_FRIENDS,
    SERIES_GRAMMAR_FRIENDS,
    SERIES_IMAGINE,
    SERIES_LES_LOUSTICS,
    SUBJECT_EN,
    SUBJECT_FR,
)
from app.infrastructure.persistence.academic_content.repositories import (
    SqlAlchemyAcademicLessonRepository,
    SqlAlchemyAcademicSkillRepository,
    SqlAlchemyAcademicUnitRepository,
    SqlAlchemyAssessmentPlanRepository,
    SqlAlchemyAssessmentSectionRepository,
    SqlAlchemyBookLevelMappingRepository,
    SqlAlchemyMasLevelRepository,
)
from app.infrastructure.persistence.program.book_repositories import (
    SqlAlchemyBookSourceBookRepository,
)

NEW_REVISION = "c3d4e5f6a7b8"


def _config(database_url: str) -> Config:
    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent / "alembic.ini"
    )
    cfg = Config(repo_ini)
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def _build(db_path: str):
    command.upgrade(_config(f"sqlite:///{db_path}"), NEW_REVISION)
    return create_engine(f"sqlite:///{db_path}")


def _seed_module():
    from scripts.seed_mas_academic_content import seed

    return seed


def _book_id(session: Session, tenant_id: str, title: str) -> str | None:
    repo = SqlAlchemyBookSourceBookRepository(session, tenant_id)
    for b in repo.list_by_tenant(tenant_id):
        if b.title == title:
            return str(b.id)
    return None


def test_seed_foundation_and_book_mappings(tmp_path) -> None:
    db_path = (tmp_path / "kb.sqlite").as_posix()
    engine = _build(db_path)
    seed = _seed_module()
    with Session(engine) as session:
        seed(session, "tenant-A")

        # R1 — MAS Levels 1-12 exist, school-specific, distinct from Gov Years.
        ml_repo = SqlAlchemyMasLevelRepository(session, "tenant-A")
        levels = ml_repo.list_by_tenant("tenant-A")
        assert [lvl.mas_level_number for lvl in levels] == list(range(1, 13))
        assert [lvl.code for lvl in levels] == [f"MAS-{n}" for n in range(1, 13)]
        # 'levels' (government/academic-year) table is NOT used for MAS Levels.
        assert session.execute(text("SELECT COUNT(*) FROM levels")).scalar() == 0

        # R2/R3 — one physical F&F Book 1 serves MAS 1 and MAS 2 (no duplicate).
        fnf1 = _book_id(session, "tenant-A", "Family and Friends 1 Class Book")
        assert fnf1 is not None
        book_repo = SqlAlchemyBookSourceBookRepository(session, "tenant-A")
        assert sum(
            1 for b in book_repo.list_by_tenant("tenant-A")
            if b.title == "Family and Friends 1 Class Book"
        ) == 1
        blm_repo = SqlAlchemyBookLevelMappingRepository(session, "tenant-A")
        # list_by_mas_level takes (tenant_id, mas_level_id); collect manually:
        fnf1_maps = []
        for ml in levels:
            for m in blm_repo.list_by_mas_level("tenant-A", str(ml.id)):
                if m.source_book_id == fnf1:
                    fnf1_maps.append(m)
        mas_numbers = sorted(
            next(lvl.mas_level_number for lvl in levels if str(lvl.id) == m.mas_level_id)
            for m in fnf1_maps
        )
        assert mas_numbers == [1, 2]
        assert len(fnf1_maps) == 2

        # R4 — F&F odd/even unit ranges preserved.
        by_half = {m.half: m for m in fnf1_maps}
        assert by_half[HALF_ODD].unit_start == 1 and by_half[HALF_ODD].unit_end == 7
        assert by_half[HALF_EVEN].unit_start == 8 and by_half[HALF_EVEN].unit_end == 15

        # R5 — Beehive odd/even unit ranges preserved.
        b1 = _book_id(session, "tenant-A", "Beehive 1 Student Book")
        assert b1 is not None
        bh_maps = []
        for ml in levels:
            for m in blm_repo.list_by_mas_level("tenant-A", str(ml.id)):
                if m.source_book_id == b1:
                    bh_maps.append(m)
        bh_by_half = {m.half: m for m in bh_maps}
        assert bh_by_half[HALF_ODD].unit_start == 1 and bh_by_half[HALF_ODD].unit_end == 5
        assert bh_by_half[HALF_EVEN].unit_start == 6 and bh_by_half[HALF_EVEN].unit_end == 10

        # R6 — Édito CEFR tokens preserved (A1..C1) and mapped to MAS ranges.
        edito_a1 = _book_id(session, "tenant-A", "Édito A1 Livre de l'élève")
        edito_c1 = _book_id(session, "tenant-A", "Édito C1 Livre de l'élève")
        assert edito_a1 and edito_c1
        a1_mas = {
            next(lvl.mas_level_number for lvl in levels if str(lvl.id) == m.mas_level_id)
            for m in _maps_for_book(blm_repo, "tenant-A", levels, edito_a1)
        }
        c1_mas = {
            next(lvl.mas_level_number for lvl in levels if str(lvl.id) == m.mas_level_id)
            for m in _maps_for_book(blm_repo, "tenant-A", levels, edito_c1)
        }
        assert a1_mas == {1, 2}
        assert c1_mas == {9, 10}
        # R7 — no CEFR<->numeric equivalence column exists on the mapping table.
        cols = {c["name"] for c in inspect(engine).get_columns("academic_book_level")}
        assert "cefr" not in cols

        # R8 — Les Loustics stop at the authorized levels (1-6, not 7-12).
        book_repo2 = SqlAlchemyBookSourceBookRepository(session, "tenant-A")
        ll_titles = [b.title for b in book_repo2.list_by_tenant("tenant-A")
                     if b.title.startswith("Les Loustics ")]
        assert any(t.startswith("Les Loustics 6 ") for t in ll_titles)
        assert not any(
            t.startswith(("Les Loustics 7 ", "Les Loustics 8 ", "Les Loustics 9 ",
                          "Les Loustics 10 ", "Les Loustics 11 ", "Les Loustics 12 "))
            for t in ll_titles
        )

        # R9 — Imagine stop at the authorized levels (1-4, not 5-12).
        im_titles = [b.title for b in book_repo2.list_by_tenant("tenant-A")
                     if b.title.startswith("Imagine ")]
        assert any(t.startswith("Imagine 4 ") for t in im_titles)
        assert not any(
            t.startswith(("Imagine 5 ", "Imagine 6 ", "Imagine 7 ", "Imagine 8 ",
                          "Imagine 9 ", "Imagine 10 ", "Imagine 11 ", "Imagine 12 "))
            for t in im_titles
        )

        # R10 — Unit ordering deterministic (F&F Book 1: 1..15).
        u_repo = SqlAlchemyAcademicUnitRepository(session, "tenant-A")
        units = u_repo.list_by_book("tenant-A", fnf1)
        assert [u.unit_number for u in units] == list(range(1, 16))

        # R11 — Lesson ordering deterministic (F&F unit 1: 1..6, first is WORDS).
        l_repo = SqlAlchemyAcademicLessonRepository(session, "tenant-A")
        lessons = l_repo.list_by_unit("tenant-A", str(units[0].id))
        assert [les.lesson_number for les in lessons] == [1, 2, 3, 4, 5, 6]
        assert lessons[0].lesson_type == "WORDS"

        # R12 — Assessment scoring differs by series (F&F=5, Edito=10).
        s_repo = SqlAlchemyAssessmentSectionRepository(session, "tenant-A")
        sections = {(s.series, s.section_code): s.max_score for s in s_repo.list_by_tenant("tenant-A")}
        assert sections[(SERIES_FAMILY_AND_FRIENDS, "VOCABULARY")] == 5
        assert sections[(SERIES_EDITO, "CO")] == 10
        p_repo = SqlAlchemyAssessmentPlanRepository(session, "tenant-A")
        plans = {(p.series, p.test_type): p.max_total_score for p in p_repo.list_by_tenant("tenant-A")}
        assert plans[(SERIES_FAMILY_AND_FRIENDS, "END_OF_YEAR_TEST")] == 20
        assert plans[(SERIES_EDITO, "END_OF_YEAR_TEST")] == 40

        # R13 — Assessment results reuse the existing Assessment BC (no second
        # assessment-result table created).
        table_names = set(inspect(engine).get_table_names())
        assert "assessment_results" in table_names
        assert "academic_assessment_result" not in table_names

        # R16 — no student/enrollment/group data created by the seed.
        for t in ("students", "enrollments", "groups"):
            assert session.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar() == 0

        # R15 (baseline) — skills vocabulary seeded for EN + FR tokens.
        sk_repo = SqlAlchemyAcademicSkillRepository(session, "tenant-A")
        skills = sk_repo.list_by_tenant("tenant-A")
        en = [s for s in skills if s.subject_token == SUBJECT_EN]
        fr = [s for s in skills if s.subject_token == SUBJECT_FR]
        assert len(en) == 7 and len(fr) == 4


def _maps_for_book(blm_repo, tenant_id, levels, source_book_id):
    out = []
    for ml in levels:
        for m in blm_repo.list_by_mas_level(tenant_id, str(ml.id)):
            if m.source_book_id == source_book_id:
                out.append(m)
    return out


def test_seed_idempotent(tmp_path) -> None:
    db_path = (tmp_path / "kb_idem.sqlite").as_posix()
    engine = _build(db_path)
    seed = _seed_module()
    with Session(engine) as session:
        seed(session, "tenant-A")
        counts1 = _counts(session, "tenant-A")
    # Re-run against the same database.
    with Session(engine) as session:
        seed(session, "tenant-A")
        counts2 = _counts(session, "tenant-A")
    assert counts1 == counts2


def test_tenant_isolation(tmp_path) -> None:
    db_path = (tmp_path / "kb_tenant.sqlite").as_posix()
    engine = _build(db_path)
    seed = _seed_module()
    with Session(engine) as session:
        seed(session, "tenant-A")
        seed(session, "tenant-B")
        a = _counts(session, "tenant-A")
        b = _counts(session, "tenant-B")
    # Both tenants fully populated, independently.
    assert a == b
    assert a["academic_mas_level"] == 12
    assert a["academic_book_level"] > 0
    # Rows are scoped by tenant_id (no cross-tenant leakage).
    with Session(engine) as session:
        a_levels = SqlAlchemyMasLevelRepository(session, "tenant-A").list_by_tenant("tenant-A")
        b_levels = SqlAlchemyMasLevelRepository(session, "tenant-B").list_by_tenant("tenant-B")
        assert {str(x.id) for x in a_levels} & {str(x.id) for x in b_levels} == set()


def _counts(session: Session, tenant_id: str) -> dict[str, int]:
    tables = [
        "academic_mas_level", "academic_age_group", "academic_book_level",
        "academic_unit", "academic_lesson", "academic_skill",
        "academic_learning_objective", "academic_assessment_section",
        "academic_assessment_plan", "academic_assessment_mapping",
        "book_source_books",
    ]
    return {
        t: session.execute(
            text(f"SELECT COUNT(*) FROM {t} WHERE tenant_id = :tid")
            .bindparams(tid=tenant_id)
        ).scalar()
        for t in tables
    }


def test_seed_v3_gf_resource_cefr_didier(tmp_path) -> None:
    """V3 act deltas: Grammar Friends GRAMMAR_BOOK, resource_type + CEFR on the
    physical book catalog, GF tier mapping, strict objective gate, and Didier
    assessment blueprints kept PUBLISHER_VERIFIED (never owner-supplied)."""
    db_path = (tmp_path / "kb_v3.sqlite").as_posix()
    engine = _build(db_path)
    seed = _seed_module()
    with Session(engine) as session:
        seed(session, "tenant-A")

        # V1 — Grammar Friends is a distinct GRAMMAR_BOOK (never merged).
        book_repo = SqlAlchemyBookSourceBookRepository(session, "tenant-A")
        books = {b.title: b for b in book_repo.list_by_tenant("tenant-A")}
        gf_books = [t for t in books if t.startswith("Grammar Friends ")]
        assert len(gf_books) == 6
        for t in gf_books:
            assert books[t].resource_type == "GRAMMAR_BOOK"
            assert books[t].cefr is None
        # F&F / Beehive / Édito / Imagine books keep their own classification.
        assert books["Family and Friends 1 Class Book"].resource_type == "MAIN_COURSE_BOOK"
        assert books["Family and Friends 1 Workbook"].resource_type == "WORKBOOK"
        assert books["Beehive 1 Student Book"].resource_type == "MAIN_COURSE_BOOK"
        assert books["Beehive 1 Workbook"].resource_type == "WORKBOOK"
        assert books["Édito A1 Livre de l'élève"].resource_type == "MAIN_COURSE_BOOK"
        assert books["Édito A1 Cahier d'activités"].resource_type == "WORKBOOK"
        assert books["Imagine 1 Livre de l'élève"].resource_type == "MAIN_COURSE_BOOK"
        # Migration really added the two columns.
        cols = {c["name"] for c in inspect(engine).get_columns("book_source_books")}
        assert {"resource_type", "cefr"} <= cols

        # V2 — CEFR granular labels only where the source carries one.
        assert books["Édito A1 Livre de l'élève"].cefr == "A1"
        assert books["Édito C1 Cahier d'activités"].cefr == "C1"
        assert books["Imagine 1 Livre de l'élève"].cefr == "A1.1"
        assert books["Imagine 2 Livre de l'élève"].cefr == "A1.2"
        assert books["Imagine 3 Livre de l'élève"].cefr == "A2.1"
        assert books["Imagine 4 Livre de l'élève"].cefr == "A2.2"
        assert books["Family and Friends 1 Class Book"].cefr is None

        # V3 — GF tier mapping identical to F&F: Book N -> MAS (2N-1, 2N) with
        # the odd/even 1-7 / 8-15 unit split.
        levels = SqlAlchemyMasLevelRepository(session, "tenant-A").list_by_tenant("tenant-A")
        blm_repo = SqlAlchemyBookLevelMappingRepository(session, "tenant-A")
        gf1 = str(books["Grammar Friends 1 Student's Book"].id)
        gf1_maps = _maps_for_book(blm_repo, "tenant-A", levels, gf1)
        gf_mas = sorted(
            next(lvl.mas_level_number for lvl in levels if str(lvl.id) == m.mas_level_id)
            for m in gf1_maps
        )
        assert gf_mas == [1, 2]
        by_half = {m.half: m for m in gf1_maps}
        assert by_half[HALF_ODD].unit_start == 1 and by_half[HALF_ODD].unit_end == 7
        assert by_half[HALF_EVEN].unit_start == 8 and by_half[HALF_EVEN].unit_end == 15

        # V4 — GF units: 15 per GF book (structural); no lessons invented.
        u_repo = SqlAlchemyAcademicUnitRepository(session, "tenant-A")
        gf1_units = u_repo.list_by_book("tenant-A", gf1)
        assert [u.unit_number for u in gf1_units] == list(range(1, 16))
        l_repo = SqlAlchemyAcademicLessonRepository(session, "tenant-A")
        assert sum(len(l_repo.list_by_unit("tenant-A", str(u.id))) for u in gf1_units) == 0
        # Totals: F&F 6x15 + Beehive 6x10 + GF 6x15 = 240 units; lessons F&F
        # 6x15x6 + Beehive 6x10x6 = 540 + 360 = 900.
        assert session.execute(
            text("SELECT COUNT(*) FROM academic_unit WHERE tenant_id = :t")
            .bindparams(t="tenant-A")
        ).scalar() == 240
        assert session.execute(
            text("SELECT COUNT(*) FROM academic_lesson WHERE tenant_id = :t")
            .bindparams(t="tenant-A")
        ).scalar() == 900

        # V5 — Didier blueprints stay PUBLISHER_VERIFIED / not owner-supplied;
        # other series stay OWNER_SUPPLIED (never promoted).
        s_repo = SqlAlchemyAssessmentSectionRepository(session, "tenant-A")
        sec_prov = {(s.series, s.confidence, s.owner_supplied) for s in s_repo.list_by_tenant("tenant-A")}
        assert {(SERIES_EDITO, PUBLISHER_VERIFIED, False),
                (SERIES_IMAGINE, PUBLISHER_VERIFIED, False),
                (SERIES_FAMILY_AND_FRIENDS, OWNER_SUPPLIED, True),
                (SERIES_BEEHIVE, OWNER_SUPPLIED, True),
                (SERIES_LES_LOUSTICS, OWNER_SUPPLIED, True)} <= sec_prov
        p_repo = SqlAlchemyAssessmentPlanRepository(session, "tenant-A")
        plan_prov = {(p.series, p.confidence, p.owner_supplied) for p in p_repo.list_by_tenant("tenant-A")}
        assert {(SERIES_EDITO, PUBLISHER_VERIFIED, False),
                (SERIES_IMAGINE, PUBLISHER_VERIFIED, False),
                (SERIES_FAMILY_AND_FRIENDS, OWNER_SUPPLIED, True)} <= plan_prov

        # V6 — Learning objectives: strict no-invention gate -> nothing seeded.
        assert session.execute(
            text("SELECT COUNT(*) FROM academic_learning_objective WHERE tenant_id = :t")
            .bindparams(t="tenant-A")
        ).scalar() == 0

        # V7 — Grammar Friends is a recognized series token in the catalog.
        gf1_series = {m.series for m in _maps_for_book(blm_repo, "tenant-A", levels, gf1)}
        assert gf1_series == {SERIES_GRAMMAR_FRIENDS}
