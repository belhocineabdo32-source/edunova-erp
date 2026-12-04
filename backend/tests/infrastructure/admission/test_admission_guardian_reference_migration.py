"""ACT-27 — Guardian context on the Admission record (b8c9d0e1f2a3).

Verifies the revision performs upgrade -> downgrade -> re-upgrade on SQLite:
the nullable identity-only ``admission_requests.guardian_id`` of **ADR-037
§18.6 (Amendment A1)** appears on upgrade, is dropped on downgrade, and the
chain keeps exactly one head.

Beyond the shape, the assertions this act makes structural:

* the column is **nullable**. ACT-27 field 15 names making it NOT NULL as the
  failure that "would move ownership into Admission and contradict ADR-033
  R-4 — which GOV-02 deliberately left standing verbatim";
* the column set is asserted for **equality**, so no second guardian column
  and no ``relationship`` can be quietly added to this table later — the
  relationship kind is an attribute of the *student* link (§18.5);
* **nothing is backfilled.** §18.10 item 8 withholds the backfill because
  "creating one ``guardians`` row per distinct free-text string would be an
  invented deduplication policy". A historical request that carries
  ``guardian_name``/``guardian_phone`` upgrades to ``guardian_id IS NULL``,
  and both free-text values survive verbatim — including across the
  downgrade. This is ACT-27 field 11's "historical free-text rows remain
  readable" and field 15's "dropping the free-text columns destroys history";
* the two free-text columns are **retained, unchanged**: same names, same
  widths, still nullable (§18.6 — "likewise retained", not deprecated);
* ``students`` gains **no** ``parent_id``/``guardian_id``/``family_id``
  column. §18.6 forbids it outright: "the link table is not one option among
  two, it is the only representable shape";
* no financial column lands anywhere (§18.7, OD-8 in terms) and no
  ``families``/``households``/``siblings`` table exists;
* **no ``ondelete``** on the FK — §18.10 item 2 leaves guardian deletion
  undecided, so a CASCADE or SET NULL here would encode a policy no source
  ratifies;
* **no index** — §18.5 pins ACT-26's index set at three and says "nothing
  else"; ACT-27 field 9 authorizes an additive nullable column and no more.

Like ``f6a7b8c9d0e1`` (ACT-05's ``enrollment_id``) this is a plain
``add_column``: no enum is created or extended, so no ``autocommit_block`` is
involved. The FK is emitted on PostgreSQL only — SQLite cannot ALTER ADD
CONSTRAINT — which is what lets this suite run here.
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text

NEW_REVISION = "b8c9d0e1f2a3"
PREV_REVISION = "a7b8c9d0e1f2"

TABLE = "admission_requests"
NEW_COLUMN = "guardian_id"

# The free-text seed pair §18.6 retains. Named here so a rename or a widening
# fails this suite rather than passing silently.
FREE_TEXT = {"guardian_name": 150, "guardian_phone": 50}

# ADR-033 §5.2 plus every additive act through ACT-27. Asserted for equality:
# a second guardian reference, a ``relationship``, a ``payer_id`` or a
# ``family_id`` on this table would all fail here.
EXPECTED_COLUMNS = {
    "id",
    "tenant_id",
    "first_name",
    "last_name",
    "email",
    "phone",
    "first_name_ar",
    "last_name_ar",
    "guardian_name",
    "guardian_phone",
    "guardian_id",
    "program_id",
    "level_id",
    "subject_id",
    "student_id",
    "enrollment_id",
    "status",
    "next_follow_up_date",
    "version",
    "created_at",
    "updated_at",
}

# §18.7 in terms — the party model ships with no financial hook, "not even
# behind a feature flag or a nullable column 'for later'".
_FORBIDDEN_COLUMN_FRAGMENTS = (
    "payer",
    "billing",
    "balance",
    "discount",
    "invoice_id",
    "family",
    "household",
    "sibling",
    "is_primary",
    "emergency",
    "pick_up",
    "pickup",
    "custody",
    "relationship",
)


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


def _tables(db_path: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def _indexes(db_path: str, table: str = TABLE) -> list[dict]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return list(inspect(engine).get_indexes(table))
    finally:
        engine.dispose()


def _revision_source() -> str:
    return (
        pathlib.Path(__file__).resolve().parent.parent.parent.parent
        / "alembic"
        / "versions"
        / "b8c9d0e1f2a3_act27_admission_guardian_reference.py"
    ).read_text(encoding="utf-8")


def _revision_code() -> str:
    """The revision with its module docstring removed.

    The header prose deliberately *names* what the revision must not do —
    ``ondelete``, the backfill, ``autocommit_block`` — so the absence guards
    below read the code, not the explanation of the code."""
    return _revision_source().split('"""', 2)[-1]


def _seed_historical_request(db_path: str, request_id: str = "legacy-req-1") -> None:
    """One admission request carrying only the free-text guardian pair — the
    R-4 seed capture of what an applicant said at the desk."""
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
                    f"'{request_id}', 'school-a', 'Yacine', 'Haddad', "
                    "'Mary (free text)', '0555-legacy', "
                    "'prg-1', 'lvl-1', 'NEW', 1, "
                    "'2026-01-01 12:00:00', '2026-01-01 12:00:00')"
                )
            )
    finally:
        engine.dispose()


# ---------------------------------------------------------------------------
# The roundtrip
# ---------------------------------------------------------------------------
def test_guardian_reference_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "admission_guardian_ref.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: absent before this revision, and ACT-26's target table
    # already exists — the ordering plan field 13 requires ("the FK has no
    # target until ``guardians`` exists").
    command.upgrade(cfg, PREV_REVISION)
    assert NEW_COLUMN not in _columns(db_path)
    assert "guardians" in _tables(db_path)

    command.upgrade(cfg, NEW_REVISION)
    assert NEW_COLUMN in _columns(db_path)

    command.downgrade(cfg, PREV_REVISION)
    assert NEW_COLUMN not in _columns(db_path)

    command.upgrade(cfg, NEW_REVISION)
    assert NEW_COLUMN in _columns(db_path)


def test_the_column_set_is_exactly_the_ratified_one(tmp_path) -> None:
    db_path = (tmp_path / "admission_cols.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    assert _columns(db_path) == EXPECTED_COLUMNS


def test_the_reference_is_nullable(tmp_path) -> None:
    """ACT-27 field 9: "additive nullable reference column". Field 15 names
    NOT NULL as the failure that moves ownership into Admission."""
    db_path = (tmp_path / "admission_nullable.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    info = _column_info(db_path)
    assert info[NEW_COLUMN]["nullable"] is True
    assert "36" in str(info[NEW_COLUMN]["type"])


def test_the_revision_adds_exactly_one_column(tmp_path) -> None:
    db_path = (tmp_path / "admission_one_col.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    before = _columns(db_path)
    command.upgrade(cfg, NEW_REVISION)
    assert _columns(db_path) - before == {NEW_COLUMN}


# ---------------------------------------------------------------------------
# History is never rewritten (§18.6, §18.10 item 8)
# ---------------------------------------------------------------------------
def test_a_historical_free_text_row_upgrades_to_null_and_keeps_both_values(
    tmp_path,
) -> None:
    """The mandatory no-backfill guard.

    §18.10 item 8 withholds the backfill, so a request that names a guardian
    in free text gets **no** reference: deriving one would require deciding
    that this string is that person, which is the deduplication rule item 1
    refuses to invent."""
    db_path = (tmp_path / "admission_history.sqlite").as_posix()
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
                        "SELECT guardian_name, guardian_phone, guardian_id "
                        "FROM admission_requests WHERE id = 'legacy-req-1'"
                    )
                )
                .mappings()
                .one()
            )
            assert row["guardian_name"] == "Mary (free text)"
            assert row["guardian_phone"] == "0555-legacy"
            assert row["guardian_id"] is None
            # And no guardian row was conjured out of the string either.
            assert (
                conn.execute(text("SELECT COUNT(*) FROM guardians")).scalar() == 0
            )
    finally:
        engine.dispose()


def test_the_downgrade_destroys_no_history(tmp_path) -> None:
    """Field 15's failure mode, from the other direction: going back must not
    take the free-text pair with it."""
    db_path = (tmp_path / "admission_downgrade.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    _seed_historical_request(db_path, request_id="legacy-req-2")

    command.downgrade(cfg, PREV_REVISION)

    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.connect() as conn:
            row = (
                conn.execute(
                    text(
                        "SELECT guardian_name, guardian_phone FROM "
                        "admission_requests WHERE id = 'legacy-req-2'"
                    )
                )
                .mappings()
                .one()
            )
            assert row["guardian_name"] == "Mary (free text)"
            assert row["guardian_phone"] == "0555-legacy"
    finally:
        engine.dispose()


def test_both_free_text_columns_are_retained_unchanged(tmp_path) -> None:
    """§18.6: "``admission_requests.guardian_name`` and
    ``admission_requests.guardian_phone`` are likewise retained." Not
    altered, not dropped, not renamed, not narrowed."""
    db_path = (tmp_path / "admission_free_text.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    before = _column_info(db_path)
    command.upgrade(cfg, NEW_REVISION)
    after = _column_info(db_path)

    for column, width in FREE_TEXT.items():
        assert column in after, column
        assert after[column]["nullable"] is True, column
        assert str(width) in str(after[column]["type"]), column
        # Byte-for-byte the same declaration as before the revision.
        assert str(after[column]["type"]) == str(before[column]["type"]), column


def test_the_reference_and_the_free_text_pair_coexist_independently(
    tmp_path,
) -> None:
    """Four combinations are all storable, because §18.6 forbids
    synchronising the two in either direction."""
    db_path = (tmp_path / "admission_coexist.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO guardians (id, tenant_id, school_id, "
                    "full_name, full_name_ar, phone, version, created_at, "
                    "updated_at) VALUES ('grd-1', 'school-a', 'school-a', "
                    "'Karim Benali', NULL, '0661111111', 1, "
                    "'2026-01-01 12:00:00', '2026-01-01 12:00:00')"
                )
            )
            combos = (
                ("both", "'Mary (free text)'", "'0555-legacy'", "'grd-1'"),
                ("free-text only", "'Mary (free text)'", "'0555-legacy'", "NULL"),
                ("reference only", "NULL", "NULL", "'grd-1'"),
                ("neither", "NULL", "NULL", "NULL"),
            )
            for i, (_, name, phone, gid) in enumerate(combos):
                conn.execute(
                    text(
                        "INSERT INTO admission_requests (id, tenant_id, "
                        "first_name, last_name, guardian_name, "
                        "guardian_phone, guardian_id, program_id, level_id, "
                        "status, version, created_at, updated_at) VALUES ("
                        f"'req-{i}', 'school-a', 'A', 'B', {name}, {phone}, "
                        f"{gid}, 'prg-1', 'lvl-1', 'NEW', 1, "
                        "'2026-01-01 12:00:00', '2026-01-01 12:00:00')"
                    )
                )
        with engine.connect() as conn:
            assert (
                conn.execute(
                    text("SELECT COUNT(*) FROM admission_requests")
                ).scalar()
                == len(combos)
            )
            # The reference-only row proves the point loudest: a real guardian
            # is named and the seed fields stay empty, because referencing one
            # does not write the free text.
            row = (
                conn.execute(
                    text(
                        "SELECT guardian_name, guardian_phone, guardian_id "
                        "FROM admission_requests WHERE id = 'req-2'"
                    )
                )
                .mappings()
                .one()
            )
            assert row["guardian_name"] is None
            assert row["guardian_phone"] is None
            assert row["guardian_id"] == "grd-1"
    finally:
        engine.dispose()


# ---------------------------------------------------------------------------
# What the revision must NOT do
# ---------------------------------------------------------------------------
def test_students_gains_no_guardian_reference_column(tmp_path) -> None:
    """§18.6: "A ``parent_id``, ``guardian_id`` or ``family_id`` column on
    ``students`` is forbidden" — a column cannot express two guardians for
    one student or one guardian for many students."""
    db_path = (tmp_path / "students_untouched.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    before = _columns(db_path, "students")
    command.upgrade(cfg, NEW_REVISION)
    after = _columns(db_path, "students")

    assert after == before
    for forbidden in ("parent_id", "guardian_id", "family_id", "household_id"):
        assert forbidden not in after, forbidden
    # And the student's own free-text pair is still there (R-9).
    assert {"guardian_name", "guardian_phone"} <= after


def test_no_forbidden_column_lands_on_the_admission_request(tmp_path) -> None:
    db_path = (tmp_path / "admission_forbidden.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    columns = _columns(db_path)
    for column in columns:
        for fragment in _FORBIDDEN_COLUMN_FRAGMENTS:
            assert fragment not in column.lower(), (column, fragment)


def test_the_scan_would_catch_a_real_payer_column() -> None:
    """Negative control: the guard above can fail."""
    hits = [
        fragment
        for fragment in _FORBIDDEN_COLUMN_FRAGMENTS
        if fragment in "payer_id"
    ]
    assert hits == ["payer"]


def test_no_family_household_or_sibling_table_appears(tmp_path) -> None:
    db_path = (tmp_path / "no_family.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    for table in _tables(db_path):
        lowered = table.lower()
        for fragment in ("family", "families", "household", "sibling"):
            assert fragment not in lowered, (table, fragment)


def test_the_revision_creates_no_index(tmp_path) -> None:
    """ACT-27 field 9 authorizes a column, not an index; the three reference
    columns already on this table carry none either."""
    db_path = (tmp_path / "admission_no_index.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)
    before = {i["name"] for i in _indexes(db_path)}
    command.upgrade(cfg, NEW_REVISION)
    after = _indexes(db_path)

    assert {i["name"] for i in after} == before
    for index in after:
        assert NEW_COLUMN not in index["column_names"], index["name"]


def test_the_fk_carries_no_ondelete_and_names_guardians() -> None:
    """§18.10 item 2 leaves guardian deletion undecided — "no cascade from
    ``students``, no orphan cleanup" — so no ``ondelete`` rule may be
    encoded here, in either direction."""
    code = _revision_code()
    assert "ondelete" not in code
    assert '"guardians"' in code
    assert "fk_admission_requests_guardian_id" in code


def test_the_revision_uses_no_autocommit_block() -> None:
    """No enum is created or extended here — this is a plain ``add_column``,
    so the ``ALTER TYPE`` mechanics of ``a1b2c3d4e5f7`` have no place in it."""
    code = _revision_code()
    assert "autocommit_block" not in code
    assert "ALTER TYPE" not in code


def test_the_revision_performs_no_data_write() -> None:
    """The no-backfill ruling (§18.10 item 8) at the source level: this
    revision issues no UPDATE, INSERT or ``op.execute`` of any kind, so there
    is no code path that could derive a reference from a free-text string."""
    body = _revision_code()
    for forbidden in ("op.execute", "UPDATE ", "INSERT ", "op.bulk_insert"):
        assert forbidden not in body, forbidden


# ---------------------------------------------------------------------------
# The chain
# ---------------------------------------------------------------------------
def test_guardian_reference_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["x1y2z3a4b5c6"]  # chain head moved by I-002 (lesson entitlements)


def test_the_revision_follows_act_26() -> None:
    """Plan ACT-27 field 13: ACT-26 "must ship first: the FK has no target
    until ``guardians`` exists"."""
    script = ScriptDirectory.from_config(_config("sqlite://"))
    assert script.get_revision(NEW_REVISION).down_revision == PREV_REVISION
