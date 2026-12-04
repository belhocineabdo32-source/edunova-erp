"""ACT-01 — the Admission intake capture migration (u4d5e6f7a8b9).

Verifies the revision performs upgrade -> downgrade -> re-upgrade on SQLite:
``admission_requests.gender`` and ``admission_requests.guardian_relationship``
appear on upgrade, are dropped on downgrade, and the chain keeps exactly one
head.

Beyond the shape, the assertions this act makes structural — each one is a
verbatim owner ruling turned into a failing test:

* **both columns are nullable.** OWNER DECISION 3: existing CONFIRMED
  admissions "must NOT be backfilled by inference or fabricated defaults. They
  remain CONFIRMED." NOT NULL on either column would make that impossible to
  express, because there is no value to put in the historical rows;
* **neither column has a server default.** A default is the same fabrication
  with the blame moved to the database — "Do NOT introduce a default value"
  (DECISION 1);
* **no row is written.** The revision issues no UPDATE, INSERT or
  ``op.execute`` at all: "Do not silently mutate old records. Do not run a bulk
  data backfill." A historical request round-trips through the upgrade with
  every value it had and NULL in both new columns;
* **``students.gender`` is untouched.** DECISION 1, verbatim: "Do NOT make
  students.gender nullable." The revision does not name the table, and this
  suite asserts the column's nullability before and after are identical;
* **``student_guardians.relationship`` is untouched** on the same terms
  (DECISION 2: "Do NOT make student_guardians.relationship nullable");
* **no type is created or extended.** Both PG enums already exist — ``gender``
  from the legacy ``students`` table and ``guardianrelationship`` from
  ``a7b8c9d0e1f2`` (ACT-26) — so a second CREATE TYPE would be the
  DuplicateObject collision BCMP-006 hit live, and an ALTER TYPE ADD VALUE
  would breach §18.5's "nothing else may be added to the type under this
  authorization". Reuse is also the design: the label Admission captures is the
  label the Student BC stores, so there is no second vocabulary to drift;
* **no FK and no index**, matching every other additive column on this table.

On SQLite a PostgreSQL ENUM compiles to VARCHAR, which is what lets this suite
run here; the label sets are asserted at the source level instead.
"""
from __future__ import annotations

import pathlib
import re

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text

NEW_REVISION = "u4d5e6f7a8b9"
PREV_REVISION = "t3c4d5e6f7a8"

TABLE = "admission_requests"
GENDER_COLUMN = "gender"
RELATIONSHIP_COLUMN = "guardian_relationship"
NEW_COLUMNS = {GENDER_COLUMN, RELATIONSHIP_COLUMN}

# The two NOT NULL columns on the Student side that ACT-01 exists to feed.
# Named here so a change to either one's nullability fails this suite.
STUDENT_TABLE = "students"
STUDENT_GENDER_COLUMN = "gender"
LINK_TABLE = "student_guardians"
LINK_RELATIONSHIP_COLUMN = "relationship"


def _config(database_url: str) -> Config:
    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent / "alembic.ini"
    )
    cfg = Config(repo_ini)
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def _columns(db_path: str, table: str = TABLE) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {c["name"] for c in inspect(engine).get_columns(table)}
    finally:
        engine.dispose()


def _column_info(db_path: str, table: str = TABLE) -> dict[str, dict]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {c["name"]: c for c in inspect(engine).get_columns(table)}
    finally:
        engine.dispose()


def _indexes(db_path: str, table: str = TABLE) -> list[dict]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return list(inspect(engine).get_indexes(table))
    finally:
        engine.dispose()


def _foreign_keys(db_path: str, table: str = TABLE) -> list[dict]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return list(inspect(engine).get_foreign_keys(table))
    finally:
        engine.dispose()


def _revision_source() -> str:
    return (
        pathlib.Path(__file__).resolve().parent.parent.parent.parent
        / "alembic"
        / "versions"
        / "u4d5e6f7a8b9_act01_admission_intake_capture.py"
    ).read_text(encoding="utf-8")


def _revision_code() -> str:
    """The revision's executable code, with every docstring removed.

    All of them, not just the module's: the header prose and the two type
    helpers' docstrings deliberately *name* what the revision must not do —
    ``students.gender``'s nullability, the back-fill, CREATE TYPE,
    ``autocommit_block`` — so the absence guards below must read the code, not
    the explanation of the code. The revision contains no triple-quoted string
    that is not a docstring."""
    return re.sub(r'"""(?:.|\n)*?"""', "", _revision_source())


def _seed_historical_request(db_path: str, request_id: str = "pre-act01-req") -> None:
    """One CONFIRMED admission request as it exists before ACT-01: no gender,
    no relationship, and a guardian named only in free text.

    This is the exact row OWNER DECISION 3 legislates about."""
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO admission_requests ("
                    "id, tenant_id, first_name, last_name, "
                    "guardian_name, guardian_phone, "
                    "program_id, level_id, status, version, "
                    "created_at, updated_at) VALUES ("
                    f"'{request_id}', 'school-a', 'Nadia', 'Cherif', "
                    "'Mother (free text)', '0555-legacy', "
                    "'prg-1', 'lvl-1', 'CONFIRMED', 3, "
                    "'2026-01-01 12:00:00', '2026-01-01 12:00:00')"
                )
            )
    finally:
        engine.dispose()


# ---------------------------------------------------------------------------
# The roundtrip
# ---------------------------------------------------------------------------
def test_intake_capture_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "admission_intake.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: both absent before this revision.
    command.upgrade(cfg, PREV_REVISION)
    assert not (NEW_COLUMNS & _columns(db_path))

    command.upgrade(cfg, NEW_REVISION)
    assert NEW_COLUMNS <= _columns(db_path)

    command.downgrade(cfg, PREV_REVISION)
    assert not (NEW_COLUMNS & _columns(db_path))

    command.upgrade(cfg, NEW_REVISION)
    assert NEW_COLUMNS <= _columns(db_path)


def test_the_revision_adds_exactly_two_columns(tmp_path) -> None:
    db_path = (tmp_path / "admission_two_cols.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    before = _columns(db_path)
    command.upgrade(cfg, NEW_REVISION)
    assert _columns(db_path) - before == NEW_COLUMNS


def test_both_columns_are_nullable_with_no_default(tmp_path) -> None:
    """OWNER DECISION 1, verbatim: "Do NOT introduce a default value."

    Nullable is what lets a pre-ACT-01 row exist unchanged; the absent default
    is what stops the database from inventing the value the owner forbade
    inventing. A ``server_default`` of ``'MALE'`` here would reintroduce the
    exact fabrication ACT-01 removes from the frontend."""
    db_path = (tmp_path / "admission_nullable.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    info = _column_info(db_path)
    for column in sorted(NEW_COLUMNS):
        assert info[column]["nullable"] is True, column
        assert info[column]["default"] is None, column
    assert "server_default" not in _revision_code()


# ---------------------------------------------------------------------------
# Nothing is backfilled (OWNER DECISION 3)
# ---------------------------------------------------------------------------
def test_a_pre_act01_confirmed_request_upgrades_to_null_in_both_columns(
    tmp_path,
) -> None:
    """The mandatory no-backfill guard.

    OWNER DECISION 3: such a request "remains CONFIRMED", is not mutated, and
    is completed later by an operator supplying the missing values per record.
    So the upgrade must leave it with NULL in both columns and its status,
    version and free-text guardian pair untouched."""
    db_path = (tmp_path / "admission_no_backfill.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    _seed_historical_request(db_path)

    command.upgrade(cfg, NEW_REVISION)

    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.connect() as conn:
            row = (
                conn.execute(
                    text(
                        "SELECT status, version, gender, guardian_relationship, "
                        "guardian_name, guardian_phone, student_id "
                        "FROM admission_requests WHERE id = 'pre-act01-req'"
                    )
                )
                .mappings()
                .one()
            )
            assert row["gender"] is None
            assert row["guardian_relationship"] is None
            # Untouched: no silent mutation of an old record.
            assert row["status"] == "CONFIRMED"
            assert row["version"] == 3
            assert row["guardian_name"] == "Mother (free text)"
            assert row["guardian_phone"] == "0555-legacy"
            assert row["student_id"] is None
            # And no Student was conjured for it either.
            assert (
                conn.execute(text("SELECT COUNT(*) FROM students")).scalar() == 0
            )
    finally:
        engine.dispose()


def test_the_downgrade_destroys_no_other_history(tmp_path) -> None:
    """Going back takes the two captured values — the only place they were ever
    written — and nothing else."""
    db_path = (tmp_path / "admission_downgrade.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    _seed_historical_request(db_path, request_id="pre-act01-req-2")

    command.downgrade(cfg, PREV_REVISION)

    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.connect() as conn:
            row = (
                conn.execute(
                    text(
                        "SELECT status, version, guardian_name, guardian_phone "
                        "FROM admission_requests WHERE id = 'pre-act01-req-2'"
                    )
                )
                .mappings()
                .one()
            )
            assert row["status"] == "CONFIRMED"
            assert row["version"] == 3
            assert row["guardian_name"] == "Mother (free text)"
            assert row["guardian_phone"] == "0555-legacy"
    finally:
        engine.dispose()


def test_the_revision_performs_no_data_write() -> None:
    """The no-backfill ruling at the source level: there is no code path in
    this revision that could derive a gender or a relationship for a historical
    row, because it issues no write of any kind."""
    body = _revision_code()
    for forbidden in ("op.execute", "UPDATE ", "INSERT ", "op.bulk_insert"):
        assert forbidden not in body, forbidden


# ---------------------------------------------------------------------------
# The Student side is untouched (OWNER DECISIONS 1 and 2)
# ---------------------------------------------------------------------------
def test_students_gender_stays_not_null(tmp_path) -> None:
    """OWNER DECISION 1, verbatim: "Do NOT make students.gender nullable."

    ACT-01 satisfies the constraint by capturing the value, never by relaxing
    the column. Asserted before and after so a future relaxation on this
    revision fails here rather than in production."""
    db_path = (tmp_path / "students_gender.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    before = _column_info(db_path, STUDENT_TABLE)
    command.upgrade(cfg, NEW_REVISION)
    after = _column_info(db_path, STUDENT_TABLE)

    assert before[STUDENT_GENDER_COLUMN]["nullable"] is False
    assert after[STUDENT_GENDER_COLUMN]["nullable"] is False
    # The whole table, not just the one column: nothing else moved either.
    assert set(after) == set(before)
    assert STUDENT_TABLE not in _revision_code()


def test_student_guardians_relationship_stays_not_null(tmp_path) -> None:
    """OWNER DECISION 2, verbatim: "Do NOT make student_guardians.relationship
    nullable." The relationship is captured at intake instead — "Do NOT defer
    the relationship decision to the Student page"."""
    db_path = (tmp_path / "student_guardians.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    before = _column_info(db_path, LINK_TABLE)
    command.upgrade(cfg, NEW_REVISION)
    after = _column_info(db_path, LINK_TABLE)

    assert before[LINK_RELATIONSHIP_COLUMN]["nullable"] is False
    assert after[LINK_RELATIONSHIP_COLUMN]["nullable"] is False
    assert set(after) == set(before)
    assert LINK_TABLE not in _revision_code()


def test_no_table_other_than_admission_requests_changes(tmp_path) -> None:
    """The blast radius, asserted rather than asserted-about: one table's
    column set changes and every other table in the schema is identical."""
    db_path = (tmp_path / "admission_blast_radius.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)

    engine = create_engine(f"sqlite:///{db_path}")
    try:
        tables = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()
    before = {t: _columns(db_path, t) for t in tables}

    command.upgrade(cfg, NEW_REVISION)

    engine = create_engine(f"sqlite:///{db_path}")
    try:
        assert set(inspect(engine).get_table_names()) == tables
    finally:
        engine.dispose()
    after = {t: _columns(db_path, t) for t in tables}

    changed = {t for t in tables if after[t] != before[t]}
    assert changed == {TABLE}


# ---------------------------------------------------------------------------
# What the revision must NOT do
# ---------------------------------------------------------------------------
def test_the_revision_creates_no_type_and_extends_none() -> None:
    """Both PG enums already exist, so this revision reuses them:
    ``create_type=False`` on both, no ``.create()``, no CREATE TYPE and no
    ALTER TYPE ADD VALUE (which would breach §18.5's "nothing else may be added
    to the type under this authorization"). A second CREATE TYPE is the
    DuplicateObject collision BCMP-006 hit live."""
    code = _revision_code()
    assert code.count("create_type=False") == 2
    assert "CREATE TYPE" not in code
    assert "ALTER TYPE" not in code
    assert ".create(" not in code
    assert ".drop(" not in code
    assert "autocommit_block" not in code


def test_the_revision_reuses_the_two_ratified_label_sets() -> None:
    """The labels are asserted at the source level because SQLite compiles a PG
    ENUM to VARCHAR and cannot be asked. Two gender labels and three
    relationship labels — the ratified sets, named by the types the Student BC
    already stores."""
    code = _revision_code()
    assert 'name="gender"' in code
    assert 'name="guardianrelationship"' in code
    for label in ("MALE", "FEMALE", "FATHER", "MOTHER", "OTHER"):
        assert f'"{label}"' in code, label
    for absent in ("UNKNOWN", "UNSPECIFIED", "OTHER_GENDER", "GUARDIAN", "TUTOR"):
        assert f'"{absent}"' not in code, absent


def test_the_revision_creates_no_index(tmp_path) -> None:
    """Enum-valued attributes, not references: nothing joins on them, and this
    table's three existing reference columns carry no index either."""
    db_path = (tmp_path / "admission_no_index.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    before = {i["name"] for i in _indexes(db_path)}
    command.upgrade(cfg, NEW_REVISION)
    after = _indexes(db_path)

    assert {i["name"] for i in after} == before
    for index in after:
        assert not (NEW_COLUMNS & set(index["column_names"])), index["name"]
    assert "create_index" not in _revision_code()


def test_the_revision_creates_no_foreign_key(tmp_path) -> None:
    """``guardian_relationship`` describes the pair the existing
    ``guardian_id`` reference forms (ADR-037 §18.5); it references nothing
    itself, and there is no table of relationship kinds to point at."""
    db_path = (tmp_path / "admission_no_fk.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    before = len(_foreign_keys(db_path))
    command.upgrade(cfg, NEW_REVISION)
    assert len(_foreign_keys(db_path)) == before
    code = _revision_code()
    assert "create_foreign_key" not in code
    assert "ForeignKey" not in code
    assert "ondelete" not in code


def test_the_revision_adds_no_check_constraint() -> None:
    """The enum type is the constraint. A CHECK naming the labels a second time
    would be a second vocabulary to keep in step."""
    code = _revision_code()
    assert "create_check_constraint" not in code
    assert "CheckConstraint" not in code


# ---------------------------------------------------------------------------
# The chain
# ---------------------------------------------------------------------------
def test_intake_capture_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["x1y2z3a4b5c6"]  # chain head moved by I-002 (lesson entitlements)


def test_the_revision_follows_the_r2_program_subject_backfill() -> None:
    """ACT-01 is applied on top of R-2's ``t3c4d5e6f7a8``, which the mandate
    requires to remain untouched."""
    script = ScriptDirectory.from_config(_config("sqlite://"))
    assert script.get_revision(NEW_REVISION).down_revision == PREV_REVISION
