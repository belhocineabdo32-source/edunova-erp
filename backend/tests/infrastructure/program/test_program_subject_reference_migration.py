"""R-2.2 — ``programs.subject_id`` (t3c4d5e6f7a8).

Verifies migration t3c4d5e6f7a8 performs upgrade -> downgrade -> re-upgrade on
SQLite: the column is absent before the revision, present and NULLABLE after,
gone again on downgrade, and the chain keeps exactly one head.

This revision is schema-only. Every existing Program starts with a NULL
``subject_id``, including active and inactive rows in every school. No Subject
reference is inferred from a Program's code or name, even when Subjects exist.
Existing business fields, audit fields and concurrency tokens remain unchanged.
Populating the reference is left to the application.

The PostgreSQL-only FK ``fk_programs_subject_id`` is skipped on SQLite;
these tests do not verify PostgreSQL FK creation or enforcement.
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text

NEW_REVISION = "t3c4d5e6f7a8"
PREV_REVISION = "b8c9d0e1f2a3"
TABLE = "programs"
COLUMN = "subject_id"
INDEX = "ix_programs_subject_id"

SCHOOL_1 = "school-1"
SCHOOL_2 = "school-2"
SCHOOL_3 = "school-3"

# ADR-044 Phase 1 tables: the reference is Program's alone.
UNTOUCHED_TABLES = ("curricula", "levels", "scopes", "subjects")


def _config(database_url: str) -> Config:
    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent / "alembic.ini"
    )
    cfg = Config(repo_ini)
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def _tables(db_path: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def _columns(db_path: str, table: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {c["name"] for c in inspect(engine).get_columns(table)}
    finally:
        engine.dispose()


def _nullable(db_path: str, table: str) -> dict[str, bool]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {
            c["name"]: bool(c["nullable"])
            for c in inspect(engine).get_columns(table)
        }
    finally:
        engine.dispose()


def _indexes(db_path: str, table: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {i["name"] for i in inspect(engine).get_indexes(table)}
    finally:
        engine.dispose()


def _rows(db_path: str, sql: str) -> list[tuple]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.connect() as conn:
            return [tuple(r) for r in conn.execute(text(sql))]
    finally:
        engine.dispose()


_SUBJECT_INSERT = (
    "INSERT INTO subjects "
    "(id, school_id, tenant_id, version, code, name, token, description, "
    " display_order, color, icon, is_active, created_at, updated_at) "
    "VALUES (:id, :school_id, :school_id, 1, :code, :name, :token, NULL, "
    " 1, NULL, NULL, :is_active, '2026-01-01 12:00:00', "
    " '2026-01-01 12:00:00')"
)

_PROGRAM_INSERT = (
    "INSERT INTO programs "
    "(id, school_id, tenant_id, version, code, name, description, "
    " display_order, is_active, requires_placement_test, created_at, "
    " updated_at, created_by, updated_by) "
    "VALUES (:id, :school_id, :school_id, 1, :code, :name, NULL, "
    " 1, :is_active, 0, '2026-01-01 12:00:00', '2026-01-01 12:00:00', "
    " NULL, NULL)"
)

# The live catalogue, reproduced at the shape it has BEFORE this revision:
# school-1 holds the nine MAS programs and three Subjects, school-2 holds its
# own English Subject plus a same-named program, and school-3 holds a
# same-named program with no Subject at all.
_SUBJECT_SEED = (
    ("subj-1-en", SCHOOL_1, "Eng", "ENGLISH", "EN", 1),
    ("subj-1-fr", SCHOOL_1, "01", "francais", "FR", 1),
    ("subj-1-math", SCHOOL_1, "MATH", "Mathematics", None, 0),
    ("subj-2-en", SCHOOL_2, "Eng", "ENGLISH", "EN", 1),
)

_PROGRAM_SEED = (
    ("p-ff", SCHOOL_1, "Family and Friends", "Family and Friends", 1),
    ("p-bee", SCHOOL_1, "Beehive", "Beehive", 1),
    ("p-eng", SCHOOL_1, "eng", "ENGLISH", 0),
    ("p-pl1", SCHOOL_1, "PRG-PL1", "English Placement Track", 1),
    ("p-loustics", SCHOOL_1, "Les Loustics", "Les Loustics", 1),
    ("p-imagine", SCHOOL_1, "Imagine", "Imagine", 1),
    ("p-edito", SCHOOL_1, "Edito", "Edito", 1),
    ("p-grammar", SCHOOL_1, "Grammar Friends", "Grammar Friends", 0),
    ("p-b1", SCHOOL_1, "PRG-B1", "Beginner Track", 0),
    ("p-bee-2", SCHOOL_2, "Beehive", "Beehive", 1),
    ("p-bee-3", SCHOOL_3, "Beehive", "Beehive", 1),
)


def _seed(db_path: str) -> None:
    """Seed ``subjects`` and ``programs`` at PREV_REVISION."""
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.begin() as conn:
            for sid, school, code, name, token, active in _SUBJECT_SEED:
                conn.execute(
                    text(_SUBJECT_INSERT),
                    {
                        "id": sid, "school_id": school, "code": code,
                        "name": name, "token": token, "is_active": active,
                    },
                )
            for pid, school, code, name, active in _PROGRAM_SEED:
                conn.execute(
                    text(_PROGRAM_INSERT),
                    {
                        "id": pid, "school_id": school, "code": code,
                        "name": name, "is_active": active,
                    },
                )
    finally:
        engine.dispose()


def _upgraded_with_seed(tmp_path, stem: str) -> tuple[str, Config]:
    db_path = (tmp_path / f"{stem}.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    _seed(db_path)
    command.upgrade(cfg, NEW_REVISION)
    return db_path, cfg

def test_subject_reference_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "program_subject_cycle.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: the column does not exist before this revision.
    command.upgrade(cfg, PREV_REVISION)
    assert COLUMN not in _columns(db_path, TABLE)
    columns_before = _columns(db_path, TABLE)

    # Upgrade — exactly one new column on `programs`.
    command.upgrade(cfg, NEW_REVISION)
    columns_after = _columns(db_path, TABLE)
    assert columns_after == columns_before | {COLUMN}
    assert INDEX in _indexes(db_path, TABLE)

    # Downgrade — the column and its index are gone, the table is otherwise
    # intact.
    command.downgrade(cfg, PREV_REVISION)
    assert _columns(db_path, TABLE) == columns_before
    assert INDEX not in _indexes(db_path, TABLE)

    # Re-upgrade — restored identically, proving the revision is re-runnable.
    command.upgrade(cfg, NEW_REVISION)
    assert _columns(db_path, TABLE) == columns_after
    assert INDEX in _indexes(db_path, TABLE)


def test_the_column_is_nullable(tmp_path) -> None:
    """The new reference permits existing Programs to remain unassigned."""
    db_path, _ = _upgraded_with_seed(tmp_path, "program_subject_nullable")
    assert _nullable(db_path, TABLE)[COLUMN] is True


def test_every_existing_program_starts_with_a_null_subject_reference(tmp_path) -> None:
    """No reference is inferred from code, name, lifecycle or available Subjects.

    Compare every seeded id across all schools so missing rows cannot make the
    NULL check succeed vacuously.
    """
    db_path, _ = _upgraded_with_seed(tmp_path, "program_subject_all_null")
    assert _rows(
        db_path, f"SELECT id, {COLUMN} FROM {TABLE} ORDER BY id",
    ) == [(pid, None) for pid, *_ in sorted(_PROGRAM_SEED)]


def test_existing_inactive_programs_stay_unchanged_and_unassigned(tmp_path) -> None:
    """Existing inactive Programs keep their names, state and NULL references."""
    db_path, _ = _upgraded_with_seed(tmp_path, "program_subject_nulls")
    assert _rows(
        db_path,
        f"SELECT code, name, is_active, {COLUMN} FROM {TABLE} "
        f"WHERE code IN ('Grammar Friends', 'PRG-B1') ORDER BY code",
    ) == [
        ("Grammar Friends", "Grammar Friends", 0, None),
        ("PRG-B1", "Beginner Track", 0, None),
    ]


def test_every_existing_program_is_preserved(tmp_path) -> None:
    """"The implementation must preserve existing Programs." No row is
    recreated, no identifier changes, no row is dropped — the id set and every
    pre-existing business column are byte-identical across the upgrade."""
    db_path = (tmp_path / "program_subject_preserve.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    _seed(db_path)
    select_before = (
        f"SELECT id, school_id, tenant_id, code, name, description, "
        f"display_order, is_active, requires_placement_test "
        f"FROM {TABLE} ORDER BY id"
    )
    before = _rows(db_path, select_before)
    assert len(before) == len(_PROGRAM_SEED)

    command.upgrade(cfg, NEW_REVISION)
    assert _rows(db_path, select_before) == before


def test_the_upgrade_preserves_audit_and_concurrency_fields(tmp_path) -> None:
    """Adding the reference leaves existing audit fields and versions unchanged."""
    db_path, _ = _upgraded_with_seed(tmp_path, "program_subject_audit")
    assert _rows(
        db_path,
        f"SELECT DISTINCT version, updated_at, updated_by FROM {TABLE}",
    ) == [(1, "2026-01-01 12:00:00", None)]
    assert _rows(
        db_path, f"SELECT DISTINCT created_at, created_by FROM {TABLE}",
    ) == [("2026-01-01 12:00:00", None)]


def test_reupgrade_leaves_every_subject_reference_null(tmp_path) -> None:
    """Reintroducing the column leaves every existing Program unassigned."""
    db_path, cfg = _upgraded_with_seed(tmp_path, "program_subject_reupgrade")
    command.downgrade(cfg, PREV_REVISION)
    command.upgrade(cfg, NEW_REVISION)
    assert _rows(
        db_path, f"SELECT id, {COLUMN} FROM {TABLE} ORDER BY id",
    ) == [(pid, None) for pid, *_ in sorted(_PROGRAM_SEED)]


def test_downgrade_preserves_every_row(tmp_path) -> None:
    """Dropping the reference preserves all seeded rows and business fields."""
    db_path, cfg = _upgraded_with_seed(tmp_path, "program_subject_downgrade")
    command.downgrade(cfg, PREV_REVISION)
    assert COLUMN not in _columns(db_path, TABLE)
    assert _rows(
        db_path,
        f"SELECT id, school_id, code, name, is_active FROM {TABLE} ORDER BY id",
    ) == [
        (pid, school, code, name, active)
        for pid, school, code, name, active in sorted(_PROGRAM_SEED)
    ]


def test_the_revision_adds_exactly_one_column_and_no_table(tmp_path) -> None:
    """R-2 is an operational integrity repair, not an academic redesign: no
    junction table (the relationship is 1─*, so a reference column is the whole
    of it), no Academic Year axis, no qualification model, and no companion
    column carrying a denormalized Subject code, name or token — which would
    duplicate a domain fact the reference already resolves."""
    db_path = (tmp_path / "program_subject_boundary.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    tables_before = _tables(db_path)
    columns_before = _columns(db_path, TABLE)

    command.upgrade(cfg, NEW_REVISION)

    assert _tables(db_path) == tables_before
    assert _columns(db_path, TABLE) == columns_before | {COLUMN}
    # No junction/assignment table is introduced. ``academic_years`` is *not*
    # listed here — it predates R-2 (BCMP-011); what R-2 must not do is give
    # ``programs`` an Academic Year axis, which the column check below asserts.
    for table in (
        "program_subjects",
        "subject_programs",
        "program_subject_assignments",
        "program_qualifications",
    ):
        assert table not in _tables(db_path)
    forbidden = ("subject_code", "subject_name", "subject_token", "academic_year")
    for column in _columns(db_path, TABLE):
        assert column not in forbidden, column
        assert "academic_year" not in column, column


def test_the_reference_is_added_to_programs_and_nowhere_else(tmp_path) -> None:
    db_path = (tmp_path / "program_subject_scope.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    before = {t: _columns(db_path, t) for t in UNTOUCHED_TABLES}

    command.upgrade(cfg, NEW_REVISION)
    for table in UNTOUCHED_TABLES:
        assert _columns(db_path, table) == before[table], table


def test_subject_reference_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["x1y2z3a4b5c6"]  # chain head moved by I-002 (lesson entitlements)


def test_subject_reference_revision_follows_act27() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    revision = script.get_revision(NEW_REVISION)
    assert revision.down_revision == PREV_REVISION



