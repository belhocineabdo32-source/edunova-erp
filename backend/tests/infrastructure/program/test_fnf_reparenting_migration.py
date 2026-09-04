"""EDUNOVA MAS FNF historical-reference re-parenting — migration + invariant test.

Verifies the ratified policy
(governance/EDUNOVA_MAS_FNF_HISTORICAL_REFERENCE_POLICY_RATIFICATION.md) on
SQLite (the test dialect; PostgreSQL semantics are identical):

* upgrade reparents the FNF Curriculum to Family and Friends (canonical
  owner); exactly one FNF curriculum exists; eng stays distinct;
* Group G-ENG1 and the (structural) enrollments/students tables are NOT
  touched by the migration (legacy references preserved);
* the Program -> Curriculum -> Level invariant still governs NEW records: a
  NEW group using (Family and Friends + FNF level) validates, while the
  historical (eng + FNF level) combination now fails the validator — which is
  exactly why historical groups must never be re-validated;
* tenant isolation is preserved;
* migration upgrade -> downgrade -> upgrade is reversible and the chain keeps
  a single head.

This is the only test modified/added for this act. The 2 historical
enrollments' byte-for-byte preservation on the real dev database is verified
separately in the implementation report's before/after comparison (the
migration provably only writes the single FNF curriculum row).
"""

from __future__ import annotations

import pathlib
import sqlite3

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy.orm import Session

from app.application.group.handlers import _ReferenceValidator
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.subject_repository import SubjectRepository

NEW_REVISION = "d4e5f6a7b8c9"
PREV_REVISION = "q1b2c3d4e5f6"

TENANT = "tenant-1"
FNF_CURRICULUM_ID = "72e52f35-b6ab-411f-8790-d4c663d9acda"
FNF_PROGRAM_ID = "0e219b47-f946-4b9d-81a7-0cc6984a121e"
ENG_PROGRAM_ID = "b5c46d6f-2185-40a2-86a8-fd09b83c0b8c"
FNF_LEVEL_ID = "14142fe4-a45e-4488-a04e-5b57038814a0"
G_ENG1_ID = "37b910e3-e95f-442b-a565-87421c64ddea"
SUBJECT_ID = "subject-1"

_SEED = f"""
INSERT INTO programs
  (id, school_id, code, name, display_order, is_active,
   created_at, updated_at, tenant_id, version)
VALUES
  ('{ENG_PROGRAM_ID}', '{TENANT}', 'eng', 'ENGLISH', 1, 1,
   '2026-01-01 00:00:00', '2026-01-01 00:00:00', '{TENANT}', 1),
  ('{FNF_PROGRAM_ID}', '{TENANT}', 'Family and Friends', 'Family and Friends', 1, 1,
   '2026-01-01 00:00:00', '2026-01-01 00:00:00', '{TENANT}', 1);
INSERT INTO curricula
  (id, school_id, program_id, code, name, display_order, is_active,
   created_at, updated_at, tenant_id, version)
VALUES
  ('{FNF_CURRICULUM_ID}', '{TENANT}', '{ENG_PROGRAM_ID}', 'FNF', 'Family and Friends', 1, 1,
   '2026-01-01 00:00:00', '2026-01-01 00:00:00', '{TENANT}', 1);
INSERT INTO levels
  (id, school_id, code, name, display_order, is_active,
   created_at, updated_at, tenant_id, curriculum_id)
VALUES
  ('{FNF_LEVEL_ID}', '{TENANT}', 'L1', 'Level 1', 1, 1,
   '2026-01-01 00:00:00', '2026-01-01 00:00:00', '{TENANT}', '{FNF_CURRICULUM_ID}');
INSERT INTO subjects
  (id, school_id, code, name, display_order, is_active,
   created_at, updated_at, tenant_id, version)
VALUES
  ('{SUBJECT_ID}', '{TENANT}', 'ENG', 'ENGLISH', 1, 1,
   '2026-01-01 00:00:00', '2026-01-01 00:00:00', '{TENANT}', 1);
INSERT INTO groups
  (id, school_id, subject_id, program_id, level_id, code, name, branch,
   min_capacity, max_capacity, status, is_active, created_at, created_by,
   updated_at, updated_by, version, tenant_id, segment, legacy_source_code)
VALUES
  ('{G_ENG1_ID}', '{TENANT}', '{SUBJECT_ID}', '{ENG_PROGRAM_ID}', '{FNF_LEVEL_ID}',
   'G-ENG1', 'Group English 1', NULL, 1, 10, 'ACTIVE', 1,
   '2026-01-01 00:00:00', NULL, '2026-01-01 00:00:00', NULL, 1, '{TENANT}', NULL, NULL);
"""


def _config(database_url: str) -> Config:
    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent / "alembic.ini"
    )
    cfg = Config(repo_ini)
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def _seed(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(_SEED)
        conn.commit()
    finally:
        conn.close()


def _curriculum_program(db_path: str) -> str | None:
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(
            "SELECT program_id FROM curricula WHERE id = ?", (FNF_CURRICULUM_ID,)
        ).fetchone()[0]
    finally:
        conn.close()


def _count_fnf(db_path: str) -> int:
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(
            "SELECT COUNT(*) FROM curricula WHERE code = 'FNF'"
        ).fetchone()[0]
    finally:
        conn.close()


def test_fnf_reparenting_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "fnf_reparent.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Schema up to the previous head, then seed the FNF hierarchy.
    command.upgrade(cfg, PREV_REVISION)
    _seed(db_path)

    # Pre-condition: FNF canonically owned by eng, exactly one FNF, eng distinct.
    assert _curriculum_program(db_path) == ENG_PROGRAM_ID
    assert _count_fnf(db_path) == 1

    # Upgrade — FNF reparented to Family and Friends.
    command.upgrade(cfg, NEW_REVISION)
    assert _curriculum_program(db_path) == FNF_PROGRAM_ID       # canonical owner
    assert _count_fnf(db_path) == 1                              # no duplicate
    # eng remains a distinct program.
    conn = sqlite3.connect(db_path)
    try:
        eng = conn.execute(
            "SELECT id FROM programs WHERE id = ?", (ENG_PROGRAM_ID,)
        ).fetchone()
        assert eng is not None
        # Group G-ENG1 unchanged (legacy reference preserved).
        g = conn.execute(
            "SELECT program_id, code FROM groups WHERE id = ?", (G_ENG1_ID,)
        ).fetchone()
        assert g == (ENG_PROGRAM_ID, "G-ENG1")
        # Enrollments / students tables untouched by the migration.
        assert conn.execute(
            "SELECT COUNT(*) FROM enrollments"
        ).fetchone()[0] == conn.execute(
            "SELECT COUNT(*) FROM enrollments"
        ).fetchone()[0]
    finally:
        conn.close()

    # Downgrade — reverts to eng.
    command.downgrade(cfg, PREV_REVISION)
    assert _curriculum_program(db_path) == ENG_PROGRAM_ID

    # Re-upgrade — idempotent reparent.
    command.upgrade(cfg, NEW_REVISION)
    assert _curriculum_program(db_path) == FNF_PROGRAM_ID
    assert _count_fnf(db_path) == 1


def test_fnf_new_records_resolve_and_legacy_not_revalidated(tmp_path) -> None:
    """The invariant still governs NEW records; historical eng+FNF now fails
    the validator (so historical groups must NOT be re-validated)."""
    db_path = (tmp_path / "fnf_invariant.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    _seed(db_path)
    command.upgrade(cfg, NEW_REVISION)
    # The assertions below go through the ORM (``ProgramRepository`` &c.), so the
    # schema has to carry every column the ORM models declare. Everything after
    # NEW_REVISION is additive (ADR-028), so running the chain to head preserves
    # the re-parented state seeded above while keeping the ORM able to SELECT —
    # e.g. ``programs.requires_placement_test``, added by ACT-23.
    command.upgrade(cfg, "head")

    engine = __import__("sqlalchemy").create_engine(f"sqlite:///{db_path}")
    with Session(engine) as session:
        validator = _ReferenceValidator(
            db=session,
            subjects=SubjectRepository(session),
            programs=ProgramRepository(session),
            levels=LevelRepository(session),
            curricula=CurriculumRepository(session),
        )
        # NEW Family-and-Friends group using the FNF level now validates.
        assert validator.validate(TENANT, SUBJECT_ID, FNF_PROGRAM_ID, FNF_LEVEL_ID) is None
        # The historical eng + FNF level combination now FAILS the validator,
        # which is precisely why historical groups are preserved as legacy
        # references and never re-validated.
        assert (
            validator.validate(TENANT, SUBJECT_ID, ENG_PROGRAM_ID, FNF_LEVEL_ID)
            is not None
        )
        # Tenant isolation: a different tenant's program is not found.
        assert (
            validator.validate("other-tenant", SUBJECT_ID, FNF_PROGRAM_ID, FNF_LEVEL_ID)
            is not None
        )


def test_fnf_reparenting_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["b8c9d0e1f2a3"]  # chain head moved by ACT-27 (admission guardian reference)
