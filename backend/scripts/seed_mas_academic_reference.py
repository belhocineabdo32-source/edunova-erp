"""EDUNOVA — MAS Academic Catalog normalization (GO — EXECUTE, 2026-08-20).

Implements the ratified MAS Academic Catalog normalization, additively and
idempotently, under the tenant-owned architecture (Subject -> Program ->
Curriculum -> Level -> Book Package -> Books) for the resolved tenant
(demo school EDU001):

* Two canonical MAS Subjects already exist and are PRESERVED (never duplicated):
    ENGLISH  (code='Eng', token='EN')
    FRANÇAIS (code='01',   token='FR')
  The legacy MATH subject is REFERENCED (enrollments + groups) -> deactivated
  (hidden), never deleted, and its references are left intact.
* Five canonical MAS Programs (reused where they exist). Grammar Friends is
  NOT a Program/Curriculum — it is a GRAMMAR_BOOK resource composed INTO the
  Family & Friends packages (Class Book . Workbook . Grammar Book):
    English  -> Family and Friends, Beehive
    Français  -> Les Loustics, Imagine, Édito
  Legacy programs 'eng' (ENGLISH catch-all) and 'PRG-B1' (Beginner Track) are
  REFERENCED by historical groups/enrollments/admissions -> deactivated
  (hidden), never deleted. Their curricula are deactivated likewise.
* Curricula normalized per canonical program; the existing FNF curriculum is
  REUSED under Family and Friends (no re-parenting, owner unchanged).
* Levels expanded to the full canonical MAS scheme (no CEFR<->numeric
  equivalence, no Government-Year inference):
    Family and Friends -> STARTER, L1..L12
    Beehive            -> STARTER, L1..L12
    Les Loustics       -> L1..L6
    Imagine            -> L1..L4
    Edito              -> A1, A2, B1, B2, C1   (NO C2 invented)
* Book Packages normalized per (program, book slot) from the existing
  source books — one package per book number / starter / CEFR, linked to its
  PRIMARY MAS level (the lower of the two levels a book spans). Each physical
  source book becomes one Book Product on that same level, composed into the
  package. Grammar Friends 1-6 are classified under Family and Friends and
  composed into the matching F&F package, so each F&F package carries its
  Class Book, Workbook and Grammar Book. The book->level->scope coverage is
  recorded on the package description (no scope table exists; scope linkage
  is optional/absent). No physical source book is duplicated; packages/products
  are empty-safe.

This seed does NOT import or create Students/Enrollments/Groups/Admissions,
rewrite any historical references, infer Segment or Government Grade, modify
Teacher Assignment/Attendance/Finance, redesign the Academic Content KB, or
change FNF historical policy. No destructive deletion occurs.
"""

from __future__ import annotations

import re
import sys
from datetime import date
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.program.commands import CreateCurriculumCommand, CreateLevelCommand, CreateProgramCommand
from app.application.program.handlers import (
    _CurriculumReferenceValidator,
    _LevelReferenceValidator,
    _ProgramReferenceValidator,
    CreateCurriculumHandler,
    CreateLevelHandler,
    CreateProgramHandler,
)
from app.application.program.books_handlers import (
    CreateBookPackageCommand,
    CreateBookPackageHandler,
    CreateBookProductCommand,
    CreateBookProductHandler,
)
from app.db.session import SessionLocal
from app.db.base import Base  # noqa: F401 — registers all ORM models (School/User registry)
from app.domains.program.entities.books import ACTIVE  # noqa: F401
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.program.book_repositories import (
    SqlAlchemyBookPackageItemRepository,
    SqlAlchemyBookPackageRepository,
    SqlAlchemyBookProductRepository,
    SqlAlchemyBookSourceBookRepository,
)
from app.infrastructure.persistence.program.books_tables import (
    book_packages_table,
    book_products_table,
)
from app.infrastructure.persistence.program.curriculum_repository import SqlAlchemyCurriculumRepository
from app.infrastructure.persistence.program.level_repository import SqlAlchemyLevelRepository
from app.infrastructure.persistence.program.program_repository import SqlAlchemyProgramRepository
from app.infrastructure.persistence.subject.subject_repository import SqlAlchemySubjectRepository
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.models.school import School
from app.repositories.curriculum_repository import CurriculumRepository as LegacyCurriculumRepository
from app.repositories.program_repository import ProgramRepository as LegacyProgramRepository
from app.repositories.subject_repository import SubjectRepository as LegacySubjectRepository

DEMO_SCHOOL_CODE = "EDU001"

# Canonical MAS Programs, in landing order (English first, then Français).
# Grammar Friends is deliberately NOT a Program/Curriculum — it is a
# GRAMMAR_BOOK resource composed into the Family & Friends packages.
MAS_PROGRAMS = [
    "Family and Friends",
    "Beehive",
    "Les Loustics",
    "Imagine",
    "Edito",
]

# Program -> (curriculum code, curriculum name, action) ; action in
# {REUSE, CREATE}. REUSE reuses an existing curriculum code under that program.
MAS_CURRICULA = {
    "Beehive": ("BH", "Beehive English", "REUSE"),
    "Family and Friends": ("FNF", "Family and Friends", "REUSE"),
    "Les Loustics": ("DEFAULT", "Default", "CREATE"),
    "Imagine": ("DEFAULT", "Default", "CREATE"),
    "Edito": ("DEFAULT", "Default", "CREATE"),
}

# Program -> full canonical (level_code, level_name). Idempotent; existing
# levels are preserved, only missing ones are added. Grammar Friends is not a
# Program — no GF curriculum/levels (its books are resources in F&F packages).
MAS_LEVELS = {
    "Beehive": [("STARTER", "Starter")] + [(f"L{n}", f"Level {n}") for n in range(1, 13)],
    "Family and Friends": [("STARTER", "Starter")] + [(f"L{n}", f"Level {n}") for n in range(1, 13)],
    "Les Loustics": [(f"L{n}", f"Level {n}") for n in range(1, 7)],
    "Imagine": [(f"L{n}", f"Level {n}") for n in range(1, 5)],
    "Edito": [("A1", "A1"), ("A2", "A2"), ("B1", "B1"), ("B2", "B2"), ("C1", "C1")],
}

# Short program keys for deterministic, length-bounded book codes (<=20 chars).
PROGRAM_KEY = {
    "Beehive": "BEE",
    "Family and Friends": "FNF",
    "Les Loustics": "LOU",
    "Imagine": "IMG",
    "Edito": "EDI",
}

# Edito CEFR -> spanned MAS levels (book->level->scope, no C2 invented).
EDITO_SCOPE = {
    "A1": "L1 and L2",
    "A2": "L3 and L4",
    "B1": "L5 and L6",
    "B2": "L7 and L8",
    "C1": "L9 and L10",
}

FRENCH_SUBJECT = {"code": "01", "name": "francais"}  # identified French Subject (exact, non-fuzzy)
LEGACY_PROGRAMS = ["eng", "PRG-B1"]  # deactivate (referenced), never delete


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _tenant(session: Session) -> str:
    """Resolve the demo school's id as the tenant (ADR-027: tenant = school id)."""
    school = session.query(School).filter_by(code=DEMO_SCHOOL_CODE).first()
    if school is None:
        raise RuntimeError(f"Demo school '{DEMO_SCHOOL_CODE}' not found — cannot resolve tenant")
    return str(school.id)


def _run(handler, command):
    return handler.handle(command)


def _code_of(row) -> str:
    code = getattr(row, "code")
    return getattr(code, "value", code) if not isinstance(code, str) else code


def _codes_of(repo, tenant_id: str) -> set[str]:
    return {_code_of(r) for r in repo.list_by_tenant(tenant_id)}


def _ensure_program(session, tenant_id: str, code: str, name: str) -> str:
    repo = SqlAlchemyProgramRepository(session, tenant_id=tenant_id)
    if code in _codes_of(repo, tenant_id):
        prog = next(p for p in repo.list_by_tenant(tenant_id) if _code_of(p) == code)
        return str(prog.id)
    result = _run(
        CreateProgramHandler(
            repo, SessionUnitOfWork(session), InMemoryEventPublisher(),
            # R-2.2: the validator's Subject reader is required. No
            # ``subject_id`` is seeded here, so it is never probed — the
            # reference stays "not recorded" rather than being inferred from
            # the program name.
            _ProgramReferenceValidator(repo, LegacySubjectRepository(session)),
        ),
        CreateProgramCommand(tenant_id=tenant_id, code=code, name=name),
    )
    if result.is_failure:
        raise RuntimeError(f"Program seed failed ({code}): {result.error_or_none()}")
    return str(result.unwrap().id)


def _ensure_curriculum(session, tenant_id: str, program_id: str, code: str, name: str) -> str:
    repo = SqlAlchemyCurriculumRepository(session, tenant_id=tenant_id)
    existing = [
        c for c in repo.list_by_tenant(tenant_id)
        if _code_of(c) == code and str(getattr(c, "program_id", "")) == program_id
    ]
    if existing:
        return str(existing[0].id)
    result = _run(
        CreateCurriculumHandler(
            repo, SessionUnitOfWork(session), InMemoryEventPublisher(),
            _CurriculumReferenceValidator(LegacyProgramRepository(session)),
        ),
        CreateCurriculumCommand(tenant_id=tenant_id, program_id=program_id, code=code, name=name),
    )
    if result.is_failure:
        raise RuntimeError(f"Curriculum seed failed ({code}): {result.error_or_none()}")
    return str(result.unwrap().id)


def _ensure_level(session, tenant_id: str, curriculum_id: str, code: str, name: str) -> None:
    repo = SqlAlchemyLevelRepository(session, tenant_id=tenant_id)
    for lvl in repo.list_by_tenant(tenant_id):
        if _code_of(lvl) == code and str(getattr(lvl, "curriculum_id", "")) == curriculum_id:
            return
    result = _run(
        CreateLevelHandler(
            repo, SessionUnitOfWork(session), InMemoryEventPublisher(),
            _LevelReferenceValidator(LegacyCurriculumRepository(session)),
        ),
        CreateLevelCommand(tenant_id=tenant_id, curriculum_id=curriculum_id, code=code, name=name),
    )
    if result.is_failure:
        raise RuntimeError(f"Level seed failed ({code}): {result.error_or_none()}")


def _set_french_token(session, tenant_id: str) -> str | None:
    """RATIFIED: existing French Subject -> token FR. Exact match (code + name);
    exactly one match; else BLOCKED and reported."""
    repo = SqlAlchemySubjectRepository(session, tenant_id=tenant_id)
    matches = [
        s for s in repo.list_by_tenant(tenant_id)
        if _code_of(s) == FRENCH_SUBJECT["code"] and s.name == FRENCH_SUBJECT["name"]
    ]
    if len(matches) != 1:
        return f"BLOCKED: expected exactly 1 French Subject, found {len(matches)} — not guessing"
    subject = matches[0]
    if subject.token == "FR":
        return "already FR (idempotent)"
    subject.token = "FR"
    repo.update(subject)
    session.commit()
    return "token set to FR"


# ---------------------------------------------------------------------------
# Deactivation helpers (soft, referenced records preserved)
# ---------------------------------------------------------------------------

def _deactivate_program(session, tenant_id: str, code: str) -> str:
    repo = SqlAlchemyProgramRepository(session, tenant_id=tenant_id)
    prog = repo.get_by_code(tenant_id, code)
    if prog is None:
        return f"program {code}: not found (skipped)"
    if not prog.is_active:
        return f"program {code}: already inactive (idempotent)"
    prog.is_active = False
    repo.update(prog)
    session.commit()
    return f"program {code}: deactivated (referenced, preserved)"


def _deactivate_subject(session, tenant_id: str, code: str) -> str:
    repo = SqlAlchemySubjectRepository(session, tenant_id=tenant_id)
    match = next((s for s in repo.list_by_tenant(tenant_id) if _code_of(s) == code), None)
    if match is None:
        return f"subject {code}: not found (skipped)"
    if not match.is_active:
        return f"subject {code}: already inactive (idempotent)"
    match.deactivate()
    repo.update(match)
    session.commit()
    return f"subject {code}: deactivated (referenced, preserved)"


def _deactivate_curricula_of_programs(session, tenant_id: str, legacy_program_ids: set[str]) -> list[str]:
    repo = SqlAlchemyCurriculumRepository(session, tenant_id=tenant_id)
    out = []
    for cur in repo.list_by_tenant(tenant_id):
        if str(getattr(cur, "program_id", "")) in legacy_program_ids:
            if cur.is_active:
                cur.is_active = False
                repo.update(cur)
                out.append(f"curriculum {_code_of(cur)} (program {cur.program_id}): deactivated")
            else:
                out.append(f"curriculum {_code_of(cur)} (program {cur.program_id}): already inactive")
    session.commit()
    return out


# ---------------------------------------------------------------------------
# Book package / product normalization
# ---------------------------------------------------------------------------

def _classify_source_book(title: str, cefr: str | None):
    """Return (program, token, product_suffix) or None for a source-book title.

    Grammar Friends is a GRAMMAR_BOOK resource that belongs to the Family and
    Friends band — its books are composed into the F&F package, NOT modeled as
    a standalone program. Titles are classified under F&F so the book catalog
    composes them into the matching F&F package (Class Book . Workbook . Grammar).
    """
    t = (title or "").strip()
    tl = t.lower()
    if tl.startswith("grammar friends"):
        # Grammar resource for the Family and Friends band (book N <-> F&F book N).
        prog = "Family and Friends"
        m = re.search(r"\b(\d+)\b", t)
        token = m.group(1) if m else None
        if not token:
            return None
        return prog, token, "GB"
    if tl.startswith("beehive"):
        prog = "Beehive"
    elif tl.startswith("family and friends"):
        prog = "Family and Friends"
    elif tl.startswith("les loustics"):
        prog = "Les Loustics"
    elif tl.startswith("imagine"):
        prog = "Imagine"
    elif "édito" in tl or tl.startswith("edito"):
        prog = "Edito"
    else:
        return None

    # Product short suffix from the physical book type.
    if "student" in tl and "book" in tl:
        suffix = "SB"
    elif "class book" in tl:
        suffix = "CB"
    elif "workbook" in tl:
        suffix = "WB"
    elif "livre de l'élève" in tl or "livre de l eleve" in tl:
        suffix = "LE"
    elif "cahier" in tl:
        suffix = "CA"
    else:
        suffix = "BK"

    if prog == "Edito":
        token = (cefr or "").strip().upper() or None
    elif "starter" in tl:
        token = "STARTER"
    else:
        m = re.search(r"\b(\d+)\b", t)
        token = m.group(1) if m else None
    if not token:
        return None
    return prog, token, suffix


def _level_code_for(program: str, token: str) -> str:
    if program in ("Beehive", "Family and Friends", "Grammar Friends"):
        if token == "STARTER":
            return "STARTER"
        return f"L{2 * int(token) - 1}"
    if program in ("Les Loustics", "Imagine"):
        return f"L{token}"
    if program == "Edito":
        return token  # CEFR token is the level code
    raise ValueError(f"unmapped program {program}")


def _token_short(token: str) -> str:
    if token == "STARTER":
        return "ST"
    return token.zfill(2) if token.isdigit() else token


def _display_order_for(program: str, token: str) -> int:
    """token is the RAW book slot token (number / 'STARTER' / CEFR), not a level code."""
    if token == "STARTER":
        return 1
    if program == "Edito":
        return ["A1", "A2", "B1", "B2", "C1"].index(token) + 1
    return int(token)


def _coverage_text(program: str, token: str) -> str:
    """token is the RAW book slot token (number / 'STARTER' / CEFR), not a level code."""
    if program == "Edito":
        return f"Spans MAS levels {EDITO_SCOPE.get(token, token)}"
    if token == "STARTER":
        return "Starter level"
    n = int(token)
    return f"Spans MAS levels L{2 * n - 1} and L{2 * n}"


def _existing_product_entity(session, tenant_id: str, code: str) -> str | None:
    row = session.execute(
        select(book_products_table.c.entity_id).where(
            book_products_table.c.tenant_id == tenant_id,
            book_products_table.c.code == code,
            book_products_table.c.status == ACTIVE,
        )
    ).first()
    return row[0] if row else None


def _package_exists(session, tenant_id: str, code: str) -> bool:
    row = session.execute(
        select(book_packages_table.c.id).where(
            book_packages_table.c.tenant_id == tenant_id,
            book_packages_table.c.code == code,
            book_packages_table.c.status == ACTIVE,
        ).limit(1)
    ).first()
    return row is not None


def _ensure_book_product(session, tenant_id: str, level_id: str, source_book, code: str,
                         display_order: int) -> tuple[str, bool]:
    """Return (entity_id, created). Idempotent — no insert if the code is already
    ACTIVE in the tenant."""
    existing = _existing_product_entity(session, tenant_id, code)
    if existing is not None:
        return existing, False
    repo = SqlAlchemyBookProductRepository(session, tenant_id=tenant_id)
    source_repo = SqlAlchemyBookSourceBookRepository(session, tenant_id=tenant_id)
    handler = CreateBookProductHandler(
        repo, source_repo, SessionUnitOfWork(session), session,
    )
    result = handler.handle(
        CreateBookProductCommand(
            tenant_id=tenant_id,
            level_id=level_id,
            source_book_id=str(source_book.id),
            name=source_book.title,
            code=code,
            display_order=display_order,
            effective_from=date.today(),
        )
    )
    if result.is_failure:
        raise RuntimeError(f"Book product seed failed ({code}): {result.error_or_none()}")
    return str(result.unwrap().entity_id), True


def _ensure_book_package(session, tenant_id: str, level_id: str, name: str, code: str,
                        description: str, display_order: int, product_entity_ids: list[str]) -> bool:
    """Return True if a NEW package was created. Idempotent — no insert if the
    code is already ACTIVE in the tenant."""
    if _package_exists(session, tenant_id, code):
        return False
    repo = SqlAlchemyBookPackageRepository(session, tenant_id=tenant_id)
    items = SqlAlchemyBookPackageItemRepository(session, tenant_id=tenant_id)
    products = SqlAlchemyBookProductRepository(session, tenant_id=tenant_id)
    handler = CreateBookPackageHandler(repo, items, products, SessionUnitOfWork(session), session)
    result = handler.handle(
        CreateBookPackageCommand(
            tenant_id=tenant_id,
            level_id=level_id,
            name=name,
            code=code,
            description=description,
            display_order=display_order,
            effective_from=date.today(),
            product_entity_ids=product_entity_ids,
        )
    )
    if result.is_failure:
        raise RuntimeError(f"Book package seed failed ({code}): {result.error_or_none()}")
    return True


def _seed_book_catalog(session, tenant_id: str, level_map: dict[tuple[str, str], str],
                       curriculum_by_program: dict[str, str]) -> tuple[int, int]:
    """Create Book Products + Packages from the existing source books.

    Returns (products_created, packages_created) counts.
    """
    source_repo = SqlAlchemyBookSourceBookRepository(session, tenant_id=tenant_id)
    sources = source_repo.list_by_tenant(tenant_id, include_inactive=True)

    # Group source books by (program, level_code).
    slots: dict[tuple[str, str], list] = {}
    for sb in sources:
        cls = _classify_source_book(sb.title, sb.cefr)
        if cls is None:
            print(f"  ⚠ unclassified source book skipped: {sb.title!r}")
            continue
        program, token, suffix = cls
        level_code = _level_code_for(program, token)
        key = (program, level_code)
        slots.setdefault(key, []).append((sb, token, suffix))

    products_created = 0
    packages_created = 0
    for (program, level_code), books in slots.items():
        curriculum_id = curriculum_by_program[program]
        level_id = level_map.get((curriculum_id, level_code))
        if level_id is None:
            print(f"  ⚠ no level {level_code} under {program} curriculum {curriculum_id} — skip")
            continue
        pkey = PROGRAM_KEY[program]
        # code_token is derived from the primary MAS level code (STARTER/Ln/CEFR).
        code_token = _token_short(level_code)
        product_entity_ids: list[str] = []
        for idx, (sb, token, suffix) in enumerate(sorted(books, key=lambda b: b[1]), start=1):
            pcode = f"{pkey}-{code_token}-{suffix}"
            eid, created = _ensure_book_product(session, tenant_id, level_id, sb, pcode, idx)
            product_entity_ids.append(eid)
            if created:
                products_created += 1
        pkg_code = f"PKG-{pkey}-{code_token}"
        pkg_name = f"{program} {level_code}" if level_code != "STARTER" else f"{program} Starter"
        if program == "Edito":
            pkg_name = f"Édito {level_code}"
        # coverage uses the RAW book slot token (number / STARTER / CEFR).
        raw_token = next(iter(books))[1]
        pkg_desc = _coverage_text(program, raw_token)
        if _ensure_book_package(
            session, tenant_id, level_id, pkg_name, pkg_code, pkg_desc,
            _display_order_for(program, raw_token), product_entity_ids,
        ):
            packages_created += 1
    return products_created, packages_created


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    session: Session = SessionLocal()
    blocked: list[str] = []
    try:
        tenant_id = _tenant(session)
        print(f"Tenant: {tenant_id}")

        # 1) Canonical programs + curricula + full levels.
        curriculum_by_program: dict[str, str] = {}
        for name in MAS_PROGRAMS:
            program_id = _ensure_program(session, tenant_id, name, name)
            session.commit()
            curr_code, curr_name, action = MAS_CURRICULA[name]
            if action == "BLOCKED":
                blocked.append(
                    f"{name}: curriculum '{curr_code}' exists under an unexpected "
                    "program — duplication/re-parenting not authorized"
                )
                continue
            curriculum_id = _ensure_curriculum(session, tenant_id, program_id, curr_code, curr_name)
            session.commit()
            curriculum_by_program[name] = curriculum_id
            for lvl_code, lvl_name in MAS_LEVELS[name]:
                _ensure_level(session, tenant_id, curriculum_id, lvl_code, lvl_name)
            session.commit()
            print(f"  program {name}: curriculum={curr_code}, levels ensured")

        # 2) French subject token (idempotent).
        print("French token:", _set_french_token(session, tenant_id))

        # 3) Soft-deactivate referenced legacy / non-MAS reference data.
        for code in LEGACY_PROGRAMS:
            print("  " + _deactivate_program(session, tenant_id, code))
        print("  " + _deactivate_subject(session, tenant_id, "MATH"))
        legacy_ids = {
            str(p.id) for p in SqlAlchemyProgramRepository(session, tenant_id=tenant_id)
            .list_by_tenant(tenant_id) if _code_of(p) in LEGACY_PROGRAMS
        }
        for line in _deactivate_curricula_of_programs(session, tenant_id, legacy_ids):
            print("  " + line)

        # 4) Book packages / products from existing source books.
        level_repo = SqlAlchemyLevelRepository(session, tenant_id=tenant_id)
        level_map: dict[tuple[str, str], str] = {}
        for lvl in level_repo.list_by_tenant(tenant_id):
            level_map[(str(getattr(lvl, "curriculum_id", "")), _code_of(lvl))] = str(lvl.id)
        products_created, packages_created = _seed_book_catalog(
            session, tenant_id, level_map, curriculum_by_program,
        )
        session.commit()
        print(f"  book products created this run: {products_created}")
        print(f"  book packages created this run: {packages_created}")

        print("BLOCKED (reported, not invented):")
        for b in blocked:
            print("  -", b)
        print("✅ MAS Academic Catalog normalization complete (additive, idempotent).")
    except Exception as exc:  # pragma: no cover
        session.rollback()
        print(f"❌ MAS catalog normalization failed: {exc}", file=sys.stderr)
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
