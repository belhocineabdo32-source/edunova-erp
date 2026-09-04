"""ADR-044 Phase 2 — Books migration chain test.

Verifies the additive Phase-2 migration performs the full
upgrade → downgrade → re-upgrade roundtrip on SQLite (the repository's
shared-chain check): the four Books tables (with their partial unique
indexes and hard FKs) appear on upgrade and are fully removed on downgrade.
"""

from __future__ import annotations

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

from alembic import command
from app.domains.program.entities.books import (
    BookPackage,
    BookPackageItem,
    _today,
)
from app.infrastructure.persistence.program.book_repositories import (
    SqlAlchemyBookPackageItemRepository,
    SqlAlchemyBookPackageRepository,
    SqlAlchemyBookProductRepository,
    SqlAlchemyBookSourceBookRepository,
)
from tests.infrastructure.program.test_book_repositories import (
    T1,
    _product,
    _source,
)

BOOK_TABLES = {
    "book_source_books",
    "book_products",
    "book_packages",
    "book_package_items",
}
NEW_REVISION = "l6a1b2c3d8e9"
PREV_REVISION = "k5f0a2c3e7b9"


def _config() -> Config:
    import pathlib

    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent
        / "alembic.ini"
    )
    return Config(repo_ini)


def test_books_migration_upgrade_downgrade_reupgrade(tmp_path) -> None:
    database_url = f"sqlite:///{(tmp_path / 'books.sqlite').as_posix()}"
    config = _config()
    config.set_main_option("sqlalchemy.url", database_url)

    # --- upgrade creates the four books tables with indexes + FKs ---
    command.upgrade(config, NEW_REVISION)
    engine = create_engine(database_url)
    tables = set(inspect(engine).get_table_names())
    assert BOOK_TABLES <= tables
    product_indexes = {
        i["name"] for i in inspect(engine).get_indexes("book_products")
    }
    assert "uq_book_product_code_active" in product_indexes
    assert inspect(engine).get_foreign_keys("book_products")

    # --- idempotent second upgrade is a no-op; seed a realistic row ---
    command.upgrade(config, "head")
    with Session(engine) as session:
        source_repo = SqlAlchemyBookSourceBookRepository(session, tenant_id=T1)
        src = _source(title="MAS")
        source_repo.add(src)
        product_repo = SqlAlchemyBookProductRepository(session, tenant_id=T1)
        prod = _product(source_book_id=str(src.id), code="P-1")
        product_repo.add(prod)
        package_repo = SqlAlchemyBookPackageRepository(session, tenant_id=T1)
        pkg = BookPackage.create(
            tenant_id=T1, level_id="level-1", name="Pkg", code="K-1",
            effective_from=_today(),
        )
        package_repo.add(pkg)
        item_repo = SqlAlchemyBookPackageItemRepository(session, tenant_id=T1)
        item_repo.add_all([
            BookPackageItem.create(
                tenant_id=T1, package_version_id=str(pkg.id),
                product_entity_id=prod.entity_id,
                product_version_id=str(prod.id),
            )
        ])
        session.commit()
    engine.dispose()

    # --- downgrade fully removes the books tables ---
    command.downgrade(config, PREV_REVISION)
    engine = create_engine(database_url)
    assert BOOK_TABLES.isdisjoint(set(inspect(engine).get_table_names()))
    engine.dispose()

    # --- re-upgrade recreates the schema ---
    command.upgrade(config, NEW_REVISION)
    engine = create_engine(database_url)
    assert BOOK_TABLES <= set(inspect(engine).get_table_names())
    engine.dispose()


def test_books_migration_is_the_single_head() -> None:
    script = ScriptDirectory.from_config(_config())
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["b8c9d0e1f2a3"]  # chain head moved by ACT-27 (admission guardian reference)
