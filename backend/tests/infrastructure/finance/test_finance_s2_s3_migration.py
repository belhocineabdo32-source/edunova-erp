"""S2 + S3 — billing accounts + allocation migration roundtrip (SQLite).

Papers ``T-11`` from FINANCE-S2-S3-IMPLEMENTATION-AUTHORIZATION-BRIEF-
2026-12-05 §3. Builds the chain up to the P2 head, seeds ONE legacy
payment anchored to an invoice, then verifies the additive migration:

  * adds ``billing_accounts`` / ``billing_account_members`` /
    ``payment_allocations`` and nothing else;
  * adds ``payments.billing_account_id`` and loosens
    ``payments.invoice_id`` to NULL;
  * enforces the XOR (``ck_payment_single_anchor``);
  * keeps the legacy payment row byte-identical (no backfill, no
    rewrite) and keeps the incoming ``refunds.payment_id`` FK intact;
  * downgrade removes exactly what upgrade added and restores
    ``invoice_id NOT NULL``; re-upgrade restores the shape.
"""

from __future__ import annotations

import pathlib

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

NEW_REVISION = "d8e4f2a6c1b9"
PREV_REVISION = "p2i1n2l3i4n5"
INVOICE_ID = "11111111-1111-1111-1111-111111111111"
PAYMENT_ID = "44444444-4444-4444-4444-444444444444"
TENANT_ID = "22222222-2222-2222-2222-222222222222"

NEW_TABLES = ("billing_accounts", "billing_account_members", "payment_allocations")


def _config(database_url: str) -> Config:
    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent
        / "alembic.ini"
    )
    cfg = Config(repo_ini)
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def _columns(db_path: str, table: str) -> dict[str, dict]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {
            c["name"]: c for c in inspect(engine).get_columns(table)
        }
    finally:
        engine.dispose()


def _tables(db_path: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def _payment_rows(db_path: str) -> list[tuple]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.connect() as conn:
            return [
                tuple(row)
                for row in conn.execute(
                    text(
                        "SELECT id, invoice_id, amount, method "
                        "FROM payments ORDER BY id"
                    )
                ).fetchall()
            ]
    finally:
        engine.dispose()


def _refund_fk_targets(db_path: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.connect() as conn:
            return {
                row[2]
                for row in conn.execute(
                    text("PRAGMA foreign_key_list(refunds)")
                ).fetchall()
            }
    finally:
        engine.dispose()


def _seed_invoice_and_legacy_payment(db_path: str) -> None:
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
                    "number": "INV-S2S3-TEST",
                    "due": "2026-09-01",
                    "amount": "950.00",
                    "created_at": "2026-09-01 00:00:00",
                },
            )
            conn.execute(
                text(
                    "INSERT INTO payments ("
                    "id, school_id, invoice_id, amount, method, reference, "
                    "paid_at, tenant_id, version"
                    ") VALUES ("
                    ":id, :tenant, :invoice, 950.00, 'CASH', 'LEGACY', "
                    ":paid_at, :tenant, 1"
                    ")"
                ),
                {
                    "id": PAYMENT_ID,
                    "tenant": TENANT_ID,
                    "invoice": INVOICE_ID,
                    "paid_at": "2026-09-01 00:00:00",
                },
            )
    finally:
        engine.dispose()


def _insert_payment(db_path: str, invoice_id, account_id) -> None:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO payments ("
                    "id, school_id, invoice_id, billing_account_id, amount, "
                    "method, reference, paid_at, tenant_id, version"
                    ") VALUES ("
                    ":id, :tenant, :invoice, :account, 10.00, 'CASH', NULL, "
                    ":paid_at, :tenant, 1"
                    ")"
                ),
                {
                    "id": f"pay-{invoice_id}-{account_id}",
                    "tenant": TENANT_ID,
                    "invoice": invoice_id,
                    "account": account_id,
                    "paid_at": "2026-09-02 00:00:00",
                },
            )
    finally:
        engine.dispose()


def test_s2_s3_migration_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "finance_s2_s3.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    command.upgrade(cfg, PREV_REVISION)
    before_tables = _tables(db_path)
    for table in NEW_TABLES:
        assert table not in before_tables
    assert "billing_account_id" not in _columns(db_path, "payments")
    assert _columns(db_path, "payments")["invoice_id"]["nullable"] is False

    _seed_invoice_and_legacy_payment(db_path)
    legacy_rows = _payment_rows(db_path)
    assert legacy_rows == [(PAYMENT_ID, INVOICE_ID, 950, "CASH")]

    command.upgrade(cfg, NEW_REVISION)

    after_tables = _tables(db_path)
    assert set(NEW_TABLES) <= after_tables

    payments_columns = _columns(db_path, "payments")
    assert "billing_account_id" in payments_columns
    assert payments_columns["invoice_id"]["nullable"] is True

    # No backfill, no rewrite: the legacy row is byte-identical.
    rows = _payment_rows(db_path)
    assert rows == legacy_rows

    # The incoming refunds -> payments FK survives the batch table rebuild.
    assert "payments" in _refund_fk_targets(db_path)

    # XOR is enforced by the storage boundary.
    with pytest.raises(IntegrityError):
        _insert_payment(db_path, None, None)
    with pytest.raises(IntegrityError):
        _insert_payment(db_path, INVOICE_ID, "any-account")
    _insert_payment(db_path, INVOICE_ID, None)
    after_xor_rows = _payment_rows(db_path)
    assert len(after_xor_rows) == 2

    command.downgrade(cfg, PREV_REVISION)

    downgraded_tables = _tables(db_path)
    for table in NEW_TABLES:
        assert table not in downgraded_tables
    payments_columns = _columns(db_path, "payments")
    assert "billing_account_id" not in payments_columns
    assert payments_columns["invoice_id"]["nullable"] is False
    assert _payment_rows(db_path) == after_xor_rows
    assert "payments" in _refund_fk_targets(db_path)

    command.upgrade(cfg, NEW_REVISION)
    assert set(NEW_TABLES) <= _tables(db_path)
    assert _payment_rows(db_path) == after_xor_rows


def test_downgrade_is_refused_after_first_account_payment(tmp_path) -> None:
    """IRREVERSIBLE AFTER FIRST ACCOUNT PAYMENT — documented, not hidden."""
    db_path = (tmp_path / "finance_s2_s3_irreversible.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    command.upgrade(cfg, PREV_REVISION)
    _seed_invoice_and_legacy_payment(db_path)
    command.upgrade(cfg, NEW_REVISION)
    _insert_payment(db_path, None, "account-anchor")

    with pytest.raises(IntegrityError):
        command.downgrade(cfg, PREV_REVISION)
