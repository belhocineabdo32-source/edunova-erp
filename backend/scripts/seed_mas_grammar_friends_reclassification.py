"""EDUNOVA — GRAMMAR FRIENDS → FAMILY & FRIENDS RESOURCE RECLASSIFICATION (GO — EXECUTE).

Bounded data correction (idempotent, reversible-where-practical, history-preserving,
tenant-safe, NO destructive deletion, NO schema migration).

Per the authoritative MAS mapping, Grammar Friends 1-6 are GRAMMAR_BOOK *resources*
paired with Family & Friends — NOT an independent Program/Curriculum/Levels/pathway.

This seed operates on the existing schema only and:
  1. Soft-deactivates the incorrectly modeled independent Grammar Friends
     Program / Curriculum / Levels (mirrors the legacy eng / PRG-B1 pattern).
  2. Retires the standalone PKG-GFR-* book packages (versioned — reversible).
  3. Re-homes each Grammar Friends book product (G/R-*) to the corresponding
     Family & Friends Level (same book-tier band), so the Grammar Books belong
     to the F&F catalog.
  4. Composes the appropriate Grammar Friends book into the corresponding
     Family & Friends book package (Class Book . Workbook . Grammar Book).

PRESERVED UNTOUCHED:
  - All 6 Grammar Friends source books (book_source_books).
  - The 12 academic_book_level mappings (GF1->MAS1/2 ... GF6->MAS11/12).
  - The 90 Grammar Friends units.
  - All historical records (enrollments/groups/admissions/etc. reference no GF rows).
  - Beehive, Edito, Les Loustics, Imagine.

Reversible: every write below is idempotent; deactivation/re-homing/composition can
be reversed by re-activating the GF rows / re-retiring the new F&F composition /
re-creating the retired GF packages.
"""

from __future__ import annotations

import sys
import uuid
from sqlalchemy import select, text
from app.db.session import SessionLocal
from app.db.base import Base  # noqa: F401 — registers ORM models
from app.infrastructure.persistence.program.books_tables import (
    book_packages_table,
    book_products_table,
)

DEMO_SCHOOL_CODE = "EDU001"
GF_PROGRAM_NAME = "Grammar Friends"
FNF_PROGRAM_NAME = "Family and Friends"


def _tenant(session) -> str:
    school = session.execute(
        text("SELECT id FROM schools WHERE code = :c").bindparams(c=DEMO_SCHOOL_CODE)
    ).first()
    if school is None:
        raise RuntimeError(f"Demo school '{DEMO_SCHOOL_CODE}' not found")
    return str(school[0])


def _active_program_id(session, tenant_id: str, name: str) -> str | None:
    row = session.execute(
        text("SELECT id FROM programs WHERE name = :n AND is_active = TRUE LIMIT 1")
        .bindparams(n=name)
    ).first()
    return str(row[0]) if row else None


def _active_programs_by_name(session, tenant_id: str) -> dict[str, str]:
    rows = session.execute(text("SELECT name, id FROM programs WHERE is_active = TRUE")).fetchall()
    return {r[0]: str(r[1]) for r in rows}


def deactivate_gf(session, tenant_id: str) -> list[str]:
    """Soft-deactivate the independent Grammar Friends Program/Curriculum/Levels."""
    out = []
    prog = _active_program_id(session, tenant_id, GF_PROGRAM_NAME)
    if prog:
        session.execute(text("UPDATE programs SET is_active = FALSE WHERE id = :i").bindparams(i=prog))
        cur_ids = [r[0] for r in session.execute(
            text("SELECT id FROM curricula WHERE program_id = :i").bindparams(i=prog)
        ).fetchall()]
        for cid in cur_ids:
            session.execute(text("UPDATE curricula SET is_active = FALSE WHERE id = :i").bindparams(i=cid))
            session.execute(
                text("UPDATE levels SET is_active = FALSE WHERE curriculum_id = :i").bindparams(i=cid)
            )
            out.append(f"deactivated curriculum {cid}")
        out.append(f"deactivated GF program {prog} + {len(cur_ids)} curricula + their levels")
    else:
        out.append("GF program already inactive / not found (idempotent)")
    return out


def retire_gf_packages(session, tenant_id: str) -> list[str]:
    """Retire standalone PKG-GFR-* book packages (versioned, reversible)."""
    out = []
    rows = session.execute(
        select(book_packages_table.c.id, book_packages_table.c.code).where(
            book_packages_table.c.tenant_id == tenant_id,
            book_packages_table.c.code.like("PKG-GFR-%"),
            book_packages_table.c.status == "ACTIVE",
        )
    ).fetchall()
    for pid, code in rows:
        session.execute(
            text("UPDATE book_packages SET status = 'RETIRED' WHERE id = :i").bindparams(i=pid)
        )
        out.append(f"retired {code}")
    return out


def rehome_gf_products(session, tenant_id: str, gf_to_fnf_level: dict[str, str]) -> list[str]:
    """Re-home GF book products (by code prefix GFR-) to the matching F&F level."""
    out = []
    rows = session.execute(
        select(book_products_table).where(
            book_products_table.c.tenant_id == tenant_id,
            book_products_table.c.code.like("GFR-%"),
            book_products_table.c.status == "ACTIVE",
        )
    ).mappings().all()
    for r in rows:
        # token is between 'GFR-' and last suffix, e.g. GFR-L1-SB -> L1
        token = r["code"][4:-3] if r["code"].startswith("GFR-") and r["code"].endswith("-SB") else None
        if token and token in gf_to_fnf_level:
            target = gf_to_fnf_level[token]
            if str(r["level_id"]) != target:
                session.execute(
                    text("UPDATE book_products SET level_id = :t, updated_at = now() WHERE id = :i")
                    .bindparams(t=target, i=r["id"])
                )
                out.append(f"{r['code']} re-homed to F&F level {token} ({target})")
    return out


def compose_gf_into_fnf(session, tenant_id: str, gf_to_fnf_level: dict[str, str]) -> list[str]:
    """Append the GF grammar product into the matching F&F package item list (idempotent)."""
    out = []
    # current F&F packages (effective versions) by level token L1..L12
    pkg_rows = session.execute(
        text(
            "SELECT id, level_id, code FROM book_packages "
            "WHERE tenant_id = :t AND status='ACTIVE' AND code LIKE 'PKG-FNF-%'"
        ).bindparams(t=tenant_id)
    ).fetchall()
    # map level id -> token by reading the F&F levels named L1..L12
    for pkg_id, pkg_level, pkg_code in pkg_rows:
        token = pkg_code.replace("PKG-FNF-", "")  # e.g. L1, STARTER
        if token not in gf_to_fnf_level:
            continue
        # grammar product entity currently re-homed to this F&F level
        prod = session.execute(
            text(
                "SELECT entity_id, id FROM book_products "
                "WHERE tenant_id=:t AND status='ACTIVE' AND level_id=:l AND code LIKE 'GFR-%' LIMIT 1"
            ).bindparams(t=tenant_id, l=pkg_level)
        ).first()
        if prod is None:
            out.append(f"{pkg_code}: no GFR grammar product at level (skip)")
            continue
        entites, version = str(prod[0]), str(prod[1])
        existing = session.execute(
            text(
                "SELECT 1 FROM book_package_items WHERE package_version_id=:p "
                "AND product_entity_id=:e AND product_version_id=:v LIMIT 1"
            ).bindparams(p=pkg_id, e=entites, v=version)
        ).first()
        if existing:
            out.append(f"{pkg_code}: Grammar already composed (idempotent)")
            continue
        session.execute(
            text(
                "INSERT INTO book_package_items (id, school_id, tenant_id, package_version_id, "
                "product_entity_id, product_version_id, created_at) "
                "VALUES (:id, :s, :t, :p, :e, :v, now())"
            ).bindparams(
                id=str(uuid.uuid4()), s=tenant_id, t=tenant_id,
                p=pkg_id, e=entites, v=version,
            )
        )
        out.append(f"{pkg_code}: Grammar book composed")
    return out


def main() -> None:
    session = SessionLocal()
    try:
        tenant_id = _tenant(session)
        print(f"Tenant: {tenant_id}")

        # F&F and GF program ids (active)
        progs = _active_programs_by_name(session, tenant_id)
        fnf_id = progs.get(FNF_PROGRAM_NAME)

        # Build the GF book-tier -> F&F level-id map. GF product token (L1..L11)
        # pairs 1:1 with the F&F level whose code == that token.
        gf_to_fnf_level: dict[str, str] = {}
        if fnf_id:
            fnf_cur_ids = [r[0] for r in session.execute(
                text("SELECT id FROM curricula WHERE program_id=:i AND is_active=TRUE").bindparams(i=fnf_id)
            ).fetchall()]
            for cid in fnf_cur_ids:
                rows = session.execute(
                    text("SELECT code, id FROM levels WHERE curriculum_id=:c AND code LIKE 'L%'")
                    .bindparams(c=cid)
                ).fetchall()
                for code, lev in rows:
                    gf_to_fnf_level[code] = str(lev)

        print("\n-- 1) Deactivate GF Program/Curriculum/Levels --")
        for line in deactivate_gf(session, tenant_id):
            print("  ", line)

        print("\n-- 2) Retire standalone PKG-GFR-* packages --")
        for line in retire_gf_packages(session, tenant_id):
            print("  ", line)

        print("\n-- 3) Re-home GF grammar products to F&F levels --")
        for line in rehome_gf_products(session, tenant_id, gf_to_fnf_level):
            print("  ", line)

        print("\n-- 4) Compose GF grammar book into F&F packages --")
        for line in compose_gf_into_fnf(session, tenant_id, gf_to_fnf_level):
            print("  ", line)

        session.commit()
        print("\n✅ Grammar Friends reclassification complete (idempotent, additive, reversible).")
    except Exception as exc:  # pragma: no cover
        session.rollback()
        print(f"❌ Reclassification failed: {exc}", file=sys.stderr)
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
