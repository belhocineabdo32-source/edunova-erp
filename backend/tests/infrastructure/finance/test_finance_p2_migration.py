"""P2 — invoice lines + audited discount migration roundtrip (SQLite).

Builds the chain up to the pre-P2 head, seeds one legacy invoice, then
verifies the additive migration adds exactly ``invoice_lines`` +
``financial_contracts.discount_reason`` / ``discount_actor_id``, backfills
one aggregate ``TUITION`` line equal to the invoice amount (D4), and that
downgrade removes exactly them; re-upgrade restores them.
"""

from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

NEW_REVISION = "p2i1n2l3i4n5"
PREV_REVISION = "f1i2n3a4n5c6"
INVOICE_ID = "11111111-1111-1111-1111-111111111111"
TENANT_ID = "22222222-2222-2222-2222-222222222222"


def _config(database_url: str) -> Config:
    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent
        / "alembic.ini"
    )
    cfg = Config(repo_ini)
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def _columns(db_path: str, table: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {c["name"] for c in inspect(engine).get_columns(table)}
    finally:
        engine.dispose()


def _tables(db_path: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def _seed_invoice(db_path: str, amount: str = "950.00") -> None:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO invoices ("
                    "id, school_id, contract_id, number, due_date, amount, "
                    "balance, status, created_at, tenant_id, version"
                    ") VALUES ("
                    ":id, :tenant, :contract, :number, :due, :amount, "
                    ":amount, 'PENDING', :created_at, :tenant, 1"
                    ")"
                ),
                {
                    "id": INVOICE_ID,
                    "tenant": TENANT_ID,
                    "contract": "33333333-3333-3333-3333-333333333333",
                    "number": "INV-P2-TEST",
                    "due": "2026-09-01",
                    "amount": amount,
                    "created_at": "2026-09-01 00:00:00",
                },
            )
    finally:
        engine.dispose()


def _lines(db_path: str) -> list[tuple[str, str, str]]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.connect() as conn:
            return [
                (row[0], row[1], str(row[2]))
                for row in conn.execute(
                    text(
                        "SELECT invoice_id, line_type, amount "
                        "FROM invoice_lines ORDER BY invoice_id"
                    )
                ).fetchall()
            ]
    finally:
        engine.dispose()


def test_p2_invoice_lines_migration_upgrade_downgrade_reupgrade(
    tmp_path,
) -> None:
    db_path = (tmp_path / "finance_p2.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    command.upgrade(cfg, PREV_REVISION)
    assert "invoice_lines" not in _tables(db_path)
    assert "discount_reason" not in _columns(
        db_path, "financial_contracts"
    )
    assert "discount_actor_id" not in _columns(
        db_path, "financial_contracts"
    )

    _seed_invoice(db_path)

    command.upgrade(cfg, NEW_REVISION)
    assert "invoice_lines" in _tables(db_path)
    contract_columns = _columns(db_path, "financial_contracts")
    assert {"discount_reason", "discount_actor_id"} <= contract_columns
    assert _lines(db_path) == [(INVOICE_ID, "TUITION", "950")]

    command.downgrade(cfg, PREV_REVISION)
    assert "invoice_lines" not in _tables(db_path)
    contract_columns = _columns(db_path, "financial_contracts")
    assert "discount_reason" not in contract_columns
    assert "discount_actor_id" not in contract_columns

    command.upgrade(cfg, NEW_REVISION)
    assert "invoice_lines" in _tables(db_path)
    assert _lines(db_path) == [(INVOICE_ID, "TUITION", "950")]
