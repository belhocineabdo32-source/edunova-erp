"""ADR-048 — Finance monthly billing migration roundtrip (SQLite).

Builds the chain up to the pre-ADR-048 head, then verifies the additive
migration adds exactly ``financial_contracts.monthly_amount``,
``invoices.period_start``, ``invoices.period_end`` and the partial unique
index ``uq_invoice_period_per_contract``; downgrade removes exactly them;
re-upgrade restores them.
"""

from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

NEW_REVISION = "f1i2n3a4n5c6"
PREV_REVISION = "x1y2z3a4b5c6"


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


def _index_names(db_path: str, table: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {
            i["name"] for i in inspect(engine).get_indexes(table) if i["name"]
        }
    finally:
        engine.dispose()


def test_monthly_billing_migration_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "finance_gc1.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    command.upgrade(cfg, PREV_REVISION)
    assert "monthly_amount" not in _columns(db_path, "financial_contracts")
    assert "period_start" not in _columns(db_path, "invoices")
    assert "period_end" not in _columns(db_path, "invoices")
    assert "uq_invoice_period_per_contract" not in _index_names(
        db_path, "invoices"
    )

    command.upgrade(cfg, NEW_REVISION)
    assert "monthly_amount" in _columns(db_path, "financial_contracts")
    invoice_columns = _columns(db_path, "invoices")
    assert {"period_start", "period_end"} <= invoice_columns
    assert "uq_invoice_period_per_contract" in _index_names(
        db_path, "invoices"
    )

    command.downgrade(cfg, PREV_REVISION)
    assert "monthly_amount" not in _columns(db_path, "financial_contracts")
    assert "period_start" not in _columns(db_path, "invoices")
    assert "period_end" not in _columns(db_path, "invoices")
    assert "uq_invoice_period_per_contract" not in _index_names(
        db_path, "invoices"
    )

    command.upgrade(cfg, NEW_REVISION)
    assert "monthly_amount" in _columns(db_path, "financial_contracts")
    assert "uq_invoice_period_per_contract" in _index_names(
        db_path, "invoices"
    )
