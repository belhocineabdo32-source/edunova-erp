"""ACT-23 - ``programs.requires_placement_test`` (e5f6a7b8c3d4).

Verifies migration e5f6a7b8c3d4 performs upgrade -> downgrade -> re-upgrade on
SQLite: the column is absent before the revision, present and NOT NULL after,
gone again on downgrade, and the chain keeps exactly one head.

Three properties are asserted beyond the shape, because ADR-033 §20.6/§20.8
(Amendment A2) make them structural rather than incidental:

* **pre-existing programs default to not requiring a test** (plan ACT-23 field
  11, verbatim: "a test that existing programs default to not requiring a
  test"). A row inserted before the upgrade reads back ``false``, which is the
  field-15 risk the ``false`` default exists to remove - defaulting to true
  would declare a placement requirement for every program that exists and,
  once ACT-25 builds the gate, halt admissions;
* **the column lands on ``programs`` and nowhere else** - §20.6 says "Not on
  ``curricula``, ``levels`` or ``scopes``", and §20.8 narrows ADR-044's
  re-affirmation by exactly the same one column, so the ADR-044 Phase 1 tables
  are asserted untouched; and
* **exactly one column is released** - the diff creates no ``PlacementPolicy``
  table (§20.8 keeps the name forbidden), no scoring/band/grade/mapping column
  (§20.6/§20.10 leave all of it undecided), no fee/price/amount column (CR-A6,
  blocked by GOV-09), and none of ACT-24's three ``admission_placement_*``
  tables.

Like c3d4e5f6a9b1 and unlike a1b2c3d4e5f7 this revision touches no PostgreSQL
enum and creates no table, so the ``autocommit_block`` and the "PG has no DROP
VALUE" caveat do not apply and the downgrade is complete rather than partial.
The ADR-028 additive-only rule is satisfied by construction: one ADD COLUMN, no
existing column altered, no drop and no rename.
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text

NEW_REVISION = "e5f6a7b8c3d4"
PREV_REVISION = "d4e5f6a7b2c3"
TABLE = "programs"
COLUMN = "requires_placement_test"

# §20.6: the flag is Program's alone. These are the ADR-044 Phase 1 tables that
# §20.8 explicitly denies a placement dimension.
UNTOUCHED_TABLES = ("curricula", "levels", "scopes")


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


def _insert_legacy_program(db_path: str, program_id: str = "legacy-prog-1") -> None:
    """A program row shaped as it exists BEFORE this revision."""
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO programs "
                    "(id, school_id, tenant_id, version, code, name, "
                    " description, display_order, is_active, created_at, "
                    " updated_at) "
                    "VALUES (:id, 'tenant-a', 'tenant-a', 1, 'LEG-1', "
                    " 'Legacy Program', NULL, 1, 1, "
                    " '2026-01-01 12:00:00', '2026-01-01 12:00:00')"
                ),
                {"id": program_id},
            )
    finally:
        engine.dispose()


def test_requires_placement_test_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "program_placement_flag.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: the column does not exist before this revision.
    command.upgrade(cfg, PREV_REVISION)
    assert COLUMN not in _columns(db_path, TABLE)

    # Upgrade - exactly one new column on `programs`.
    command.upgrade(cfg, NEW_REVISION)
    columns_after = _columns(db_path, TABLE)
    assert COLUMN in columns_after

    # Downgrade - the column is gone and the table is otherwise intact.
    command.downgrade(cfg, PREV_REVISION)
    assert COLUMN not in _columns(db_path, TABLE)
    assert columns_after - {COLUMN} == _columns(db_path, TABLE)

    # Re-upgrade - restored identically, proving the revision is re-runnable.
    command.upgrade(cfg, NEW_REVISION)
    assert _columns(db_path, TABLE) == columns_after


def test_the_column_is_not_null(tmp_path) -> None:
    """§20.6: ``BOOLEAN NOT NULL DEFAULT false``. NOT NULL is what makes the
    flag a statement rather than three-valued - there is no "undecided"
    placement requirement, because a program that says nothing requires
    nothing."""
    db_path = (tmp_path / "program_placement_notnull.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    assert _nullable(db_path, TABLE)[COLUMN] is False


def test_existing_programs_default_to_not_requiring_a_test(tmp_path) -> None:
    """Plan ACT-23 field 11 + field 15 / §20.6: the additive column must leave
    every pre-existing program declaring nothing.

    A row written before the upgrade reads back ``false`` afterwards, and an
    insert that omits the column after the upgrade also gets ``false`` - so
    neither legacy data nor a legacy writer can accidentally declare a
    placement requirement. Defaulting to true is the failure this asserts
    against: it would gate every program and halt admissions once ACT-25 lands
    the gate."""
    db_path = (tmp_path / "program_placement_legacy.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    command.upgrade(cfg, PREV_REVISION)
    _insert_legacy_program(db_path)

    command.upgrade(cfg, NEW_REVISION)

    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.connect() as conn:
            # The pre-existing row was back-filled with the false default.
            assert (
                conn.execute(
                    text(
                        f"SELECT {COLUMN} FROM {TABLE} WHERE id='legacy-prog-1'"
                    )
                ).scalar()
                in (0, False)
            )
            # And the row is otherwise untouched (ADR-028 additive-only).
            assert (
                conn.execute(
                    text(f"SELECT code FROM {TABLE} WHERE id='legacy-prog-1'")
                ).scalar()
                == "LEG-1"
            )

        # The server default is retained, not dropped after the back-fill:
        # an insert that omits the column still lands on false.
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO programs "
                    "(id, school_id, tenant_id, version, code, name, "
                    " description, display_order, is_active, created_at, "
                    " updated_at) "
                    "VALUES ('post-1', 'tenant-a', 'tenant-a', 1, 'POST-1', "
                    " 'Post Upgrade', NULL, 1, 1, "
                    " '2026-02-01 12:00:00', '2026-02-01 12:00:00')"
                )
            )
        with engine.connect() as conn:
            assert (
                conn.execute(
                    text(f"SELECT {COLUMN} FROM {TABLE} WHERE id='post-1'")
                ).scalar()
                in (0, False)
            )
    finally:
        engine.dispose()


def test_the_flag_is_not_added_to_curricula_levels_or_scopes(tmp_path) -> None:
    """§20.6: "Not on ``curricula``, ``levels`` or ``scopes``." §20.8 narrows
    ADR-044's re-affirmation by exactly this one column, so ADR-044's
    configuration surface acquires no placement dimension - and §20.10 item 7
    leaves per-level variation undecided, assigning it to a future
    ADR-031/ADR-044 act rather than to this one."""
    db_path = (tmp_path / "program_placement_scope.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    command.upgrade(cfg, PREV_REVISION)
    before = {t: _columns(db_path, t) for t in UNTOUCHED_TABLES}

    command.upgrade(cfg, NEW_REVISION)
    for table in UNTOUCHED_TABLES:
        after = _columns(db_path, table)
        assert after == before[table], table
        assert COLUMN not in after, table


def test_the_revision_releases_exactly_one_column(tmp_path) -> None:
    """§20.8 / plan ACT-23 field 14: "exactly one column released".

    No ``PlacementPolicy`` object (§20.8 keeps the name forbidden - a flag
    declares *whether*, a policy would decide *how*, and deciding how is not
    Program's), no scoring band, threshold, grade or mapping table
    (§20.6/§20.10), no fee/price/amount column (the 500 DA placement fee is
    CR-A6, blocked by GOV-09), and none of ACT-24's three Admission tables."""
    db_path = (tmp_path / "program_placement_boundary.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    command.upgrade(cfg, PREV_REVISION)
    tables_before = _tables(db_path)

    command.upgrade(cfg, NEW_REVISION)

    # Not one table is created by this revision.
    assert _tables(db_path) == tables_before

    # ACT-24's tables are not here.
    for table in (
        "admission_placement_tests",
        "admission_placement_results",
        "admission_placement_level_overrides",
        "placement_policies",
    ):
        assert table not in _tables(db_path)

    # And `programs` gains no companion column beyond the flag itself.
    program_columns = _columns(db_path, TABLE)
    forbidden = (
        "policy",
        "score",
        "band",
        "grade",
        "threshold",
        "mapping",
        "fee",
        "price",
        "amount",
        "retake",
        "recommended_level",
    )
    for column in program_columns:
        assert not any(term in column for term in forbidden), column
    assert program_columns - {COLUMN} == _columns_at(cfg, tmp_path)


def _columns_at(cfg: Config, tmp_path) -> set[str]:
    """`programs` columns at the previous revision, computed on a scratch DB so
    the equality above is a real before/after comparison rather than a literal
    column list this act could quietly extend."""
    db_path = (tmp_path / "program_placement_reference.sqlite").as_posix()
    reference = _config(f"sqlite:///{db_path}")
    command.upgrade(reference, PREV_REVISION)
    return _columns(db_path, TABLE)


def test_placement_flag_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    # Chain head moved by ACT-26 (``a7b8c9d0e1f2``) and then ACT-27
    # (``b8c9d0e1f2a3``). This revision is no longer the tip, but it is still
    # the only ancestor that touches ``programs``.
    assert heads == ["x1y2z3a4b5c6"]  # chain head moved by I-002 (lesson entitlements)


def test_placement_flag_revision_follows_the_management_decisions_record() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    revision = script.get_revision(NEW_REVISION)
    assert revision.down_revision == PREV_REVISION
