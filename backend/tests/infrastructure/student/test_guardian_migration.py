"""ACT-26 — Guardian identity and the guardian-student link (a7b8c9d0e1f2).

Verifies the revision performs upgrade -> downgrade -> re-upgrade on SQLite:
the two tables of **ADR-037 §18.5 (Amendment A1)** and their three indexes
appear on upgrade, are dropped on downgrade, and the chain keeps exactly one
head.

Beyond the shape, the assertions the amendment makes structural:

* each field set is **§18.5 exactly** — nine columns each, asserted for
  equality, so no tenth can be quietly invented later;
* **no unique constraint and no unique index on ``guardians``**, on any
  column or combination — §18.5: "Two guardians may share a name and a
  phone. A uniqueness rule here would be an invented deduplication policy
  (§18.10 item 1)." Plan ACT-26 field 15 names adding one as a risk to this
  act, which makes its absence a regression guard;
* ``uq_student_guardian_pair`` **does** exist — one link per pair, because
  "the relationship kind is an *attribute* of the pair, not part of its key";
* all three indexes are **non-unique**, ``ix_guardians_tenant_phone``
  included;
* no ``email`` on ``guardians`` (R-9 names it) and no lifecycle column;
* ``students`` gains **no** ``parent_id``/``guardian_id``/``family_id``
  column and loses neither ``guardian_name`` nor ``guardian_phone`` (§18.6 —
  the two free-text columns are retained, unchanged, un-deprecated);
* ``admission_requests`` is untouched — its nullable identity-only
  ``guardian_id`` is **ACT-27's** revision, not this one;
* no financial column exists on either table (§18.7, OD-8 in terms) and no
  ``families``/``households``/``siblings`` table exists anywhere;
* ``tenant_id`` is NOT NULL on both from this, their first migration (TI-1).

Like ``f6a7b8c4d5e6`` this revision creates a **new** PostgreSQL type rather
than extending one, so no ``autocommit_block`` is involved and the downgrade
is complete: ``guardianrelationship`` is dropped, not left behind. SQLite
compiles the column to VARCHAR, which is what lets this suite run here.
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

NEW_REVISION = "a7b8c9d0e1f2"
PREV_REVISION = "f6a7b8c4d5e6"

GUARDIANS = "guardians"
LINKS = "student_guardians"
ALL_TABLES = (GUARDIANS, LINKS)

# §18.5 table (1) — nine columns. No ``email``, no ``address``,
# ``national_id``, ``occupation``, ``notes``, ``status`` or ``is_active``.
EXPECTED_GUARDIAN_COLUMNS = {
    "id",
    "tenant_id",
    "school_id",
    "full_name",
    "full_name_ar",
    "phone",
    "version",
    "created_at",
    "updated_at",
}

# §18.5 table (2) — nine columns. No ``is_primary``,
# ``is_emergency_contact``, ``can_pick_up``, ``custody_status`` or ordinal.
EXPECTED_LINK_COLUMNS = {
    "id",
    "tenant_id",
    "student_id",
    "guardian_id",
    "relationship",
    "version",
    "created_at",
    "updated_at",
    "created_by",
}

EXPECTED_INDEXES = {
    GUARDIANS: {"ix_guardians_tenant_phone"},
    LINKS: {
        "ix_student_guardians_tenant_student",
        "ix_student_guardians_tenant_guardian",
    },
}

EXPECTED_COLUMNS = {
    GUARDIANS: EXPECTED_GUARDIAN_COLUMNS,
    LINKS: EXPECTED_LINK_COLUMNS,
}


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


def _indexes(db_path: str, table: str) -> list[dict]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return list(inspect(engine).get_indexes(table))
    finally:
        engine.dispose()


def _unique_constraints(db_path: str, table: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {
            c["name"]
            for c in inspect(engine).get_unique_constraints(table)
            if c["name"]
        }
    finally:
        engine.dispose()


def _assert_full_shape(db_path: str) -> None:
    tables = _tables(db_path)
    for table in ALL_TABLES:
        assert table in tables, table
        assert _columns(db_path, table) == EXPECTED_COLUMNS[table], table
        names = {i["name"] for i in _indexes(db_path, table)}
        assert EXPECTED_INDEXES[table] <= names, (table, names)


def test_guardian_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "guardians.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: neither table exists before this revision.
    command.upgrade(cfg, PREV_REVISION)
    tables_before = _tables(db_path)
    for table in ALL_TABLES:
        assert table not in tables_before

    # Upgrade — two tables, three indexes, the exact column sets.
    command.upgrade(cfg, NEW_REVISION)
    _assert_full_shape(db_path)

    # Downgrade — both gone, and the tables of earlier acts survive. The
    # reversal is complete: the enum is a type this revision created, so PG
    # drops it (sqlite never had one).
    command.downgrade(cfg, PREV_REVISION)
    tables_after = _tables(db_path)
    for table in ALL_TABLES:
        assert table not in tables_after
    assert "students" in tables_after
    assert "admission_requests" in tables_after
    assert "admission_placement_tests" in tables_after

    # Re-upgrade — restored identically, proving the revision is re-runnable.
    command.upgrade(cfg, NEW_REVISION)
    _assert_full_shape(db_path)


def test_guardians_carries_no_uniqueness_of_any_kind(tmp_path) -> None:
    """§18.5, the load-bearing absence of this revision.

    *"Two guardians may share a name and a phone. A uniqueness rule here
    would be an invented deduplication policy (§18.10 item 1)."* Plan ACT-26
    field 15 names adding one as a risk, so this asserts the absence of
    **every** form it could take: a named constraint, a unique index, or a
    unique flag on the one index that does exist."""
    db_path = (tmp_path / "guardians_nouq.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    assert _unique_constraints(db_path, GUARDIANS) == set()
    assert [i for i in _indexes(db_path, GUARDIANS) if bool(i["unique"])] == []


def test_one_link_per_pair_is_a_database_fact(tmp_path) -> None:
    """§18.5 — ``uq_student_guardian_pair`` is ``UNIQUE(tenant_id,
    student_id, guardian_id)``.

    It is why the application layer's 409 on an already-linked pair is
    dual-enforced, and why correcting a mis-entered ``relationship`` is an
    UPDATE rather than a second row: "the same person is not simultaneously
    father and mother of one student"."""
    db_path = (tmp_path / "guardians_pair.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    assert "uq_student_guardian_pair" in _unique_constraints(db_path, LINKS)


def test_all_three_indexes_are_non_unique(tmp_path) -> None:
    """Both link directions are indexed because both are ratified reads
    (§18.2 ruling 2), and ``guardians`` is indexed on ``(tenant_id, phone)``
    because search-and-reuse looks a guardian up by phone. A unique index on
    that pair would be the deduplication policy §18.10 item 1 withholds,
    arriving through the back door."""
    db_path = (tmp_path / "guardians_ix.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    for table in ALL_TABLES:
        for index in _indexes(db_path, table):
            if index["name"] in EXPECTED_INDEXES[table]:
                # sqlite reflects the flag as 0/1, PG as a bool.
                assert bool(index["unique"]) is False, (table, index["name"])


def test_tenant_id_is_not_null_on_both_from_the_first_migration(
    tmp_path,
) -> None:
    """TI-1 / ADR-028 §9: a guardian or a link without a tenant is
    unscopeable, and backfilling one later is the failure mode the rule
    exists to prevent."""
    db_path = (tmp_path / "guardians_tenant.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    for table in ALL_TABLES:
        assert _nullable(db_path, table)["tenant_id"] is False, table


def test_nullability_matches_the_ratified_field_sets(tmp_path) -> None:
    """§18.5 fixes which columns are optional.

    ``full_name`` is NOT NULL — a guardian is a person with a name.
    ``full_name_ar`` and ``phone`` are nullable: parity with
    ``students.first_name_ar``, and neither is derived from the other
    (P-07) — a missing Arabic name is an explicit NULL, never generated. On
    the link, both sides and the kind are NOT NULL, and ``created_by`` is
    nullable because the ambient identity is capture-only and empty-safe."""
    db_path = (tmp_path / "guardians_null.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    guardians = _nullable(db_path, GUARDIANS)
    assert guardians["school_id"] is False
    assert guardians["full_name"] is False
    assert guardians["full_name_ar"] is True
    assert guardians["phone"] is True
    assert guardians["version"] is False

    links = _nullable(db_path, LINKS)
    assert links["student_id"] is False
    assert links["guardian_id"] is False
    assert links["relationship"] is False
    assert links["version"] is False
    assert links["created_by"] is True


def test_guardians_has_no_email_and_no_lifecycle_column(tmp_path) -> None:
    """R-9 — *"no guardian machinery (email etc.)"* names ``email``
    explicitly, and §4 gives a guardian no lifecycle, so there is nothing for
    a ``status``, ``is_active`` or ``deactivated_at`` column to record.
    ADR-028 P4 rules out ``deleted_at``/``was_deleted`` besides."""
    db_path = (tmp_path / "guardians_noemail.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    columns = _columns(db_path, GUARDIANS)
    for forbidden in (
        "email",
        "address",
        "national_id",
        "occupation",
        "notes",
        "status",
        "is_active",
        "deleted_at",
        "was_deleted",
        "deactivated_at",
    ):
        assert forbidden not in columns, forbidden


def test_no_financial_column_on_either_table(tmp_path) -> None:
    """§18.7, OD-8 in terms: the party model ships with **no financial hook
    at all**, "not even nullable 'for later'". §18.7 discharges §16.2 blocker
    1 only — family billing and the sibling discount stay NOT_DECIDED (OD-8,
    GD-12, E-14, GOV-10), so the first place that decision could leak into
    the schema is a nullable column here."""
    db_path = (tmp_path / "guardians_nofin.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    forbidden = (
        "payer",
        "billing",
        "account",
        "balance",
        "discount",
        "invoice",
        "fee",
        "price",
        "amount",
        "currency",
        "payment",
        "charge",
        "family",
        "household",
    )
    for table in ALL_TABLES:
        for column in _columns(db_path, table):
            assert not any(term in column for term in forbidden), (
                table,
                column,
            )


def test_no_ranking_or_pickup_column_on_the_link(tmp_path) -> None:
    """§18.10 item 4 leaves a primary guardian, an emergency contact and
    pickup authority undecided, so no column ranks the links of one student
    and none records who may collect a child."""
    db_path = (tmp_path / "guardians_norank.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    columns = _columns(db_path, LINKS)
    for forbidden in (
        "is_primary",
        "primary_contact",
        "is_emergency_contact",
        "emergency",
        "can_pick_up",
        "pickup",
        "custody_status",
        "priority",
        "rank",
        "position",
        "ordinal",
        "sort_order",
    ):
        assert forbidden not in columns, forbidden


def test_students_gains_no_reference_column_and_keeps_both_legacy_ones(
    tmp_path,
) -> None:
    """§18.6, both halves.

    A ``parent_id``, ``guardian_id`` or ``family_id`` column on ``students``
    is forbidden — "a column cannot express two guardians for one student or
    one guardian for many students", so "the link table is not one option
    among two, it is the only representable shape". And the two free-text
    columns are **retained**: ``students.guardian_name`` and
    ``students.guardian_phone`` are not altered, dropped, renamed or
    deprecated here, and no code synchronises them in either direction."""
    db_path = (tmp_path / "guardians_students.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    command.upgrade(cfg, PREV_REVISION)
    before = _columns(db_path, "students")

    command.upgrade(cfg, NEW_REVISION)
    after = _columns(db_path, "students")

    assert after == before
    assert "guardian_name" in after
    assert "guardian_phone" in after
    for forbidden in ("parent_id", "guardian_id", "family_id", "household_id"):
        assert forbidden not in after, forbidden


def test_admission_requests_is_untouched_by_this_revision(tmp_path) -> None:
    """The nullable identity-only ``admission_requests.guardian_id`` of §18.6
    is **ACT-27's** revision. §18.5's boundary — "two tables, one enum, and
    the single identity-only reference column of §18.6" — puts that column
    in a separate act, and this one may not anticipate it."""
    db_path = (tmp_path / "guardians_admission.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    command.upgrade(cfg, PREV_REVISION)
    before = _columns(db_path, "admission_requests")

    command.upgrade(cfg, NEW_REVISION)
    after = _columns(db_path, "admission_requests")

    assert after == before
    assert "guardian_id" not in after
    # The two free-text admission columns are retained, unchanged (§18.6).
    assert "guardian_name" in after
    assert "guardian_phone" in after


def test_no_family_household_or_sibling_table_exists(tmp_path) -> None:
    """§18.6 / §18.8: siblings are a **read** over ``student_guardians`` —
    "the students sharing a ``guardian_id`` within the tenant" — never a
    stored row, a cached list or a count (OD-3 point 3). §18.4 keeps
    ``persons``, ``parties`` and a party model forbidden besides."""
    db_path = (tmp_path / "guardians_notables.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    tables = _tables(db_path)
    for term in (
        "family",
        "families",
        "household",
        "sibling",
        "person",
        "part",
        "guardian_portal",
        "guardian_user",
    ):
        assert not any(term in table for table in tables), (term, tables)
    # The two authorized ones, and they are spelled exactly this way.
    assert GUARDIANS in tables
    assert LINKS in tables


def test_new_tables_start_empty_and_nothing_is_backfilled(tmp_path) -> None:
    """§18.10 item 8 withholds the backfill from
    ``students.guardian_name``/``guardian_phone``, "because any backfill
    would embed a deduplication rule". A pre-existing student with both
    columns populated therefore produces **no** guardian row, and its own
    values survive the upgrade untouched."""
    from sqlalchemy import text

    db_path = (tmp_path / "guardians_legacy.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)

    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO students "
                    "(id, school_id, tenant_id, student_code, first_name, "
                    " last_name, gender, enrollment_date, status, "
                    " guardian_name, guardian_phone, version, created_at, "
                    " updated_at) "
                    "VALUES ('legacy-1', 'tenant-a', 'tenant-a', 'STU-L1', "
                    " 'Legacy', 'Row', 'FEMALE', '2026-01-01', 'ACTIVE', "
                    " 'Mary Byron', '0555000111', 1, '2026-01-01 12:00:00', "
                    " '2026-01-01 12:00:00')"
                )
            )

        command.upgrade(cfg, NEW_REVISION)

        with engine.connect() as conn:
            row = (
                conn.execute(
                    text(
                        "SELECT guardian_name, guardian_phone FROM students "
                        "WHERE id = 'legacy-1'"
                    )
                )
                .mappings()
                .one()
            )
            assert row["guardian_name"] == "Mary Byron"
            assert row["guardian_phone"] == "0555000111"
            for table in ALL_TABLES:
                assert (
                    conn.execute(
                        text(f"SELECT COUNT(*) FROM {table}")
                    ).scalar()
                    == 0
                ), table

        # And the downgrade leaves the student row untouched too.
        command.downgrade(cfg, PREV_REVISION)
        with engine.connect() as conn:
            assert (
                conn.execute(
                    text("SELECT COUNT(*) FROM students")
                ).scalar()
                == 1
            )
    finally:
        engine.dispose()


def test_the_revision_uses_no_autocommit_block(tmp_path) -> None:
    """``guardianrelationship`` is a **new** type, created with ``CREATE
    TYPE`` and dropped on downgrade — not the ``ALTER TYPE … ADD VALUE`` case
    of ``a1b2c3d4e5f7``. Plan ACT-26 field 15 names using an
    ``autocommit_block`` here as a risk: it would be copied from the
    ``enrollmentstatus`` mechanics, where it is required, into a revision
    where it is not.

    Asserted against the revision's **AST**, so the prose above ``upgrade()``
    — which discusses the mechanics at length — cannot satisfy or trip it."""
    import ast

    source = (
        pathlib.Path(__file__).resolve().parent.parent.parent.parent
        / "alembic"
        / "versions"
        / "a7b8c9d0e1f2_act26_guardian_identity_and_link.py"
    ).read_text(encoding="utf-8")
    tree = ast.parse(source)

    # Drop every docstring first — the prose above ``upgrade()`` discusses
    # ``autocommit_block`` and ``ADD VALUE`` by name in order to rule them
    # out, and that discussion must not read as the thing itself.
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body:
            first = body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                body.pop(0)

    identifiers = set()
    literals = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            identifiers.add(node.id)
        elif isinstance(node, ast.Attribute):
            identifiers.add(node.attr)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            literals.add(node.value)

    assert "autocommit_block" not in identifiers
    assert not any("ADD VALUE" in literal.upper() for literal in literals)
    # The type is created and dropped explicitly, so the downgrade is total.
    assert {"create", "drop", "get_bind"} <= identifiers


def test_guardian_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    # ACT-27 (``b8c9d0e1f2a3``) now sits on top of this revision with the
    # nullable identity-only ``admission_requests.guardian_id`` — the FK
    # whose target this revision created. This one is no longer the tip; the
    # invariant it still guards is that there is exactly ONE.
    assert heads == ["x1y2z3a4b5c6"]  # chain head moved by I-002 (lesson entitlements)
    assert script.get_revision("b8c9d0e1f2a3").down_revision == NEW_REVISION


def test_the_revision_follows_act_24() -> None:
    """§18.5 instructs the revision to sit on "the single head current at
    implementation"; that head was ACT-24's ``f6a7b8c4d5e6``."""
    script = ScriptDirectory.from_config(_config("sqlite://"))
    assert script.get_revision(NEW_REVISION).down_revision == PREV_REVISION
