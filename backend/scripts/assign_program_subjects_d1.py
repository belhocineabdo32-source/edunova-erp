"""EDUNOVA — D1 PROGRAM → SUBJECT ASSIGNMENT (OWNER-APPROVED CONTROLLED DATA CONFIGURATION).

Bounded data correction (idempotent, history-preserving, tenant-safe, NO schema
migration, NO destructive deletion, NO name/code inference).

OWNER DECISION D1 authorizes assigning the existing Programs to their correct
Subjects using ONLY the mapping explicitly established in the product sources.

APPROVED MAPPING — three independent owner-supplied sources agree, and the
result was verified against the live catalog chain rather than inferred from
names:

  1. ``governance/MAS_ACADEMIC_CONTENT_RESEARCH_PACK_V3.md:49-54`` — the
     canonical SERIES INVENTORY carries an explicit Lang column:
     Family and Friends EN, Beehive EN, Grammar Friends EN,
     Les Loustics FR, Édito FR, Imagine FR.
  2. ``governance/MAS_ACADEMIC_CONTENT_RESEARCH_PACK_V3.md:131`` (§7.1) — the
     owner mapping from the MAS import mapping act: "across EN (F&F/GF/Beehive)
     and FR (Loustics/Édito/Imagine) tracks".
  3. ``academic_book_level.subject_token`` — OWNER_SUPPLIED rows:
     BEEHIVE/FAMILY_AND_FRIENDS/GRAMMAR_FRIENDS = EN;
     EDITO/IMAGINE/LES_LOUSTICS = FR.

Data-derived verification (no names involved), through
program → curriculum → level → book_product → book_source_book →
academic_book_level.subject_token:

    Beehive            -> EN  (series BEEHIVE, 12 products)
    Family and Friends -> EN  (FAMILY_AND_FRIENDS + GRAMMAR_FRIENDS, 18 products)
    Edito              -> FR  (EDITO, 10 products)
    Imagine            -> FR  (IMAGINE, 8 products)
    Les Loustics       -> FR  (LES_LOUSTICS, 12 products)

``Grammar Friends`` is not data-derivable through products because the GF
reclassification retired its packages and re-homed its products under Family &
Friends levels; it is assigned EN on the strength of sources 1-3 above. The
program is already inactive, so the assignment changes no creation selector.

HELD — NO OWNER MAPPING EXISTS, so D1 forbids assignment. These are reported
and deliberately left NULL:

  * ``eng``       — legacy inactive program; not in the canonical 6-series
                    inventory. Its name reads "ENGLISH" but assigning on a name
                    is exactly the inference D1 prohibits.
  * ``PRG-B1``    — demo placeholder ("Beginner Track") created to satisfy the
                    mandatory Program/Level chain for the MATH demo groups. No
                    source assigns it a Subject.
  * ``PRG-PL1``   — ACTIVE "English Placement Track" with a live group (G-PL1)
                    and 4 enrollments. Not in the canonical inventory. Its name
                    suggests English, but that is inference, so it is held for
                    an explicit owner ruling.

GUARANTEES
  * Only ``programs.subject_id`` (plus the audit triple) is written. No other
    column, no other table, no row is created or deleted.
  * A row is only ever written when ``subject_id IS NULL`` — an existing
    assignment is never overwritten, which makes the script idempotent and
    history-preserving.
  * The Subject is resolved by its ratified canonical ``subjects.token``
    (EDUNOVA_SUBJECT_CANONICAL_TOKEN_STORAGE_RATIFICATION), never by name, and
    only within the program's own ``tenant_id`` — mirroring the same-tenant
    validation the R-2.2 API enforces.

Usage:
    python -m scripts.assign_program_subjects_d1 [--dry-run]
"""

from __future__ import annotations

import sys
from datetime import datetime

from sqlalchemy import text

from app.db.base import Base  # noqa: F401 — registers ORM models
from app.db.session import SessionLocal

ACTOR = "D1-owner-decision"

# programs.code -> subjects.token. Exactly the owner-approved mapping above.
APPROVED: dict[str, str] = {
    "Family and Friends": "EN",
    "Beehive": "EN",
    "Grammar Friends": "EN",
    "Les Loustics": "FR",
    "Edito": "FR",
    "Imagine": "FR",
}

# programs.code -> why it is held. Reported, never written.
HELD: dict[str, str] = {
    "eng": "legacy inactive program; not in the canonical 6-series inventory",
    "PRG-B1": "demo placeholder for the MATH demo groups; no source assigns a Subject",
    "PRG-PL1": "ACTIVE placement track with live group/enrollments; name-only evidence is inference",
}


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    session = SessionLocal()
    try:
        rows = session.execute(
            text(
                """
                SELECT p.id, p.code, p.name, p.is_active, p.tenant_id,
                       p.subject_id, s.token AS current_token
                FROM programs p
                LEFT JOIN subjects s ON s.id = p.subject_id
                ORDER BY p.code
                """
            )
        ).mappings().all()

        print(f"{'Program':22s} | {'Current':8s} | {'Approved':8s} | Action")
        print("-" * 78)

        planned: list[tuple[str, str, str]] = []  # (program_id, subject_id, code)

        for row in rows:
            code = row["code"]
            current = row["current_token"] or "(NULL)"

            if code in HELD:
                print(f"{code:22s} | {current:8s} | {'-':8s} | HELD — {HELD[code]}")
                continue

            token = APPROVED.get(code)
            if token is None:
                # An unmapped program that is neither approved nor explicitly
                # held: report it rather than guessing.
                print(f"{code:22s} | {current:8s} | {'-':8s} | HELD — no owner mapping on record")
                continue

            if row["current_token"] == token:
                print(f"{code:22s} | {current:8s} | {token:8s} | SKIP — already assigned (idempotent)")
                continue

            if row["subject_id"] is not None:
                # A different Subject is already recorded. D1 authorizes filling
                # NULLs, not rewriting history, so this is surfaced, not changed.
                print(
                    f"{code:22s} | {current:8s} | {token:8s} | "
                    f"CONFLICT — existing assignment differs; NOT overwritten"
                )
                continue

            # Resolve the Subject by canonical token within the same tenant.
            subject = session.execute(
                text(
                    "SELECT id, code, name FROM subjects "
                    "WHERE token = :token AND tenant_id = :tenant_id"
                ),
                {"token": token, "tenant_id": row["tenant_id"]},
            ).mappings().one_or_none()

            if subject is None:
                print(
                    f"{code:22s} | {current:8s} | {token:8s} | "
                    f"BLOCKED — no Subject with token {token!r} in tenant {row['tenant_id']}"
                )
                continue

            planned.append((row["id"], subject["id"], code))
            print(
                f"{code:22s} | {current:8s} | {token:8s} | "
                f"ASSIGN -> {subject['code']} ({subject['name']})"
            )

        if not planned:
            print("\nNothing to do — configuration already matches the approved mapping.")
            return 0

        if dry_run:
            print(f"\n[DRY RUN] {len(planned)} assignment(s) would be written. No change made.")
            return 0

        now = datetime.utcnow()
        for program_id, subject_id, code in planned:
            result = session.execute(
                text(
                    """
                    UPDATE programs
                       SET subject_id = :subject_id,
                           version    = version + 1,
                           updated_at = :now,
                           updated_by = :actor
                     WHERE id = :program_id
                       AND subject_id IS NULL
                    """
                ),
                {
                    "subject_id": subject_id,
                    "now": now,
                    "actor": ACTOR,
                    "program_id": program_id,
                },
            )
            if result.rowcount != 1:  # type: ignore[attr-defined]
                raise RuntimeError(
                    f"expected exactly 1 row updated for program {code}, "
                    f"got {result.rowcount}"  # type: ignore[attr-defined]
                )

        session.commit()
        print(f"\n✅ D1 assignment complete: {len(planned)} program(s), idempotent and reversible.")
        return 0
    except Exception as exc:  # pragma: no cover — operational guard
        session.rollback()
        print(f"❌ D1 assignment failed, rolled back: {exc}", file=sys.stderr)
        return 1
    finally:
        session.close()


if __name__ == "__main__":
    raise SystemExit(main())
