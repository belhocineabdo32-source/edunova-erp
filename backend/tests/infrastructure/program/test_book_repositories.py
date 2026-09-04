"""ADR-044 Phase 2 — repository tests for the Books configuration.

In-memory SQLite, module-local fixtures (shadowing the shared program
conftest so the existing Program/Level repo tests are untouched). Covers:
round-trips, tenant isolation, optimistic locking, source-book identity
with ''-normalization, version resolution (TD §C), retirement fallback
(TD §C.5), code-uniqueness among ACTIVE versions (§K.7), package item
membership, and the mandatory historical-preservation scenario (TD §M)
verified across a database reload.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domains.program.entities.books import (
    BookCode,
    BookPackage,
    BookPackageItem,
    BookProduct,
    BookSourceBook,
    _today,
)
from app.domains.program.identifiers import BookProductId
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.program.book_repositories import (
    SqlAlchemyBookPackageItemRepository,
    SqlAlchemyBookPackageRepository,
    SqlAlchemyBookProductRepository,
    SqlAlchemyBookSourceBookRepository,
)
from app.infrastructure.persistence.program.books_tables import (
    book_source_books_table,
)

# The domain validates effective dates against its own clock (_today(),
# local date). Deriving TODAY from UTC instead makes the suite fail between
# local midnight and UTC midnight.
TODAY = _today()
T1 = "tenant-a"
T2 = "tenant-b"
LEVEL = "level-1"


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    from app.infrastructure.persistence.program.books_tables import metadata

    metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def source_repo(session):
    return SqlAlchemyBookSourceBookRepository(session, tenant_id=T1)


@pytest.fixture
def product_repo(session):
    return SqlAlchemyBookProductRepository(session, tenant_id=T1)


@pytest.fixture
def package_repo(session):
    return SqlAlchemyBookPackageRepository(session, tenant_id=T1)


@pytest.fixture
def item_repo(session):
    return SqlAlchemyBookPackageItemRepository(session, tenant_id=T1)


def _source(*, title: str = "MAS Level 1", publisher_ref: str | None = None,
            tenant_id: str = T1) -> BookSourceBook:
    return BookSourceBook.create(
        tenant_id=tenant_id, title=title, publisher_ref=publisher_ref,
    )


def _product(*, tenant_id: str = T1, entity_id: str | None = None,
             code: str = "P-1", effective_from: date = TODAY,
             level_id: str = LEVEL, source_book_id: str = "src-1",
             name: str = "Alpha") -> BookProduct:
    return BookProduct.create(
        tenant_id=tenant_id, level_id=level_id, source_book_id=source_book_id,
        name=name, code=code, effective_from=effective_from,
        entity_id=entity_id,
    )


def _package(*, tenant_id: str = T1, entity_id: str | None = None,
             code: str = "K-1", effective_from: date = TODAY,
             level_id: str = LEVEL) -> BookPackage:
    return BookPackage.create(
        tenant_id=tenant_id, level_id=level_id, name="Package",
        code=code, effective_from=effective_from, entity_id=entity_id,
    )


def _seed_source(session, *sources) -> None:
    for s in sources:
        SqlAlchemyBookSourceBookRepository(session, tenant_id=s.tenant_id).add(s)
    session.commit()


def _seed_product(session, *products, tenant_id=T1) -> None:
    repo = SqlAlchemyBookProductRepository(session, tenant_id=tenant_id)
    for p in products:
        repo.add(p)
    session.commit()


class TestSourceBookRepository:
    def test_add_get_roundtrip(self, session, source_repo) -> None:
        book = _source()
        source_repo.add(book)
        session.commit()
        loaded = source_repo.get_by_id(str(book.id))
        assert loaded is not None
        assert loaded.title == "MAS Level 1"
        assert loaded.version == 1 and loaded._base_version == 1

    def test_publisher_ref_stored_as_empty_string(self, session, source_repo) -> None:
        book = _source(publisher_ref=None)
        source_repo.add(book)
        session.commit()
        raw = session.execute(
            book_source_books_table.select().where(
                book_source_books_table.c.id == str(book.id)
            )
        ).mappings().one()
        assert raw["publisher_ref"] == ""
        # read maps '' back to None
        assert source_repo.get_by_id(str(book.id)).publisher_ref is None

    def test_exists_identity_after_normalization(self, session, source_repo) -> None:
        source_repo.add(_source(title="B", publisher_ref=None))
        session.commit()
        assert source_repo.exists_identity(T1, "B", None) is True
        assert source_repo.exists_identity(T1, "B", "") is True
        assert source_repo.exists_identity(T1, "B", "Pub") is False

    def test_duplicate_identity_rejected_at_db(self, session, source_repo) -> None:
        source_repo.add(_source(title="Dup", publisher_ref=None))
        session.commit()
        with pytest.raises(IntegrityError):
            source_repo.add(_source(title="Dup", publisher_ref=None))
        session.rollback()

    def test_update_optimistic_lock(self, session, source_repo) -> None:
        book = _source()
        source_repo.add(book)
        session.commit()
        book.apply_update({"title": "New"})
        # simulate a concurrent edit bumping the DB version
        session.execute(
            book_source_books_table.update().where(
                book_source_books_table.c.id == str(book.id)
            ).values(version=99)
        )
        session.commit()
        with pytest.raises(ConflictError):
            source_repo.update(book)
        session.rollback()

    def test_tenant_isolation(self, session, source_repo) -> None:
        other = SqlAlchemyBookSourceBookRepository(session, tenant_id=T2)
        other_book = _source(tenant_id=T2, title="Other")
        other.add(other_book)
        session.commit()
        # A T1-scoped repo must not see T2 rows.
        assert source_repo.get_by_id(str(other_book.id)) is None
        # An unscoped repo CAN see it (used only for anti-enumeration probes).
        unscoped = SqlAlchemyBookSourceBookRepository(session)
        assert unscoped.get_by_id(str(other_book.id)) is not None

    def test_unscoped_write_rejected(self, session) -> None:
        repo = SqlAlchemyBookSourceBookRepository(session)
        with pytest.raises(ValueError):
            repo.add(_source())


class TestProductRepository:
    def test_add_get_roundtrip(self, session, product_repo) -> None:
        p = _product()
        product_repo.add(p)
        session.commit()
        loaded = product_repo.get_by_id(str(p.id))
        assert loaded is not None
        assert loaded.code == BookCode("P-1")
        assert loaded.status == "ACTIVE"

    def test_code_uniqueness_among_active(self, session, product_repo) -> None:
        product_repo.add(_product(code="P-1"))
        session.commit()
        assert product_repo.active_code_in_use(T1, "P-1") is True
        assert product_repo.active_code_in_use(T1, "P-2") is False

    def test_retired_version_frees_code(self, session, product_repo) -> None:
        p = _product(code="P-1")
        product_repo.add(p)
        session.commit()
        p.retire()
        product_repo.update(p)
        session.commit()
        assert product_repo.active_code_in_use(T1, "P-1") is False

    def test_update_optimistic_lock(self, session, product_repo) -> None:
        p = _product(effective_from=TODAY + timedelta(days=30))
        product_repo.add(p)
        session.commit()
        p.apply_update({"name": "Zed"})
        from app.infrastructure.persistence.program.books_tables import (
            book_products_table,
        )
        session.execute(
            book_products_table.update().where(
                book_products_table.c.id == str(p.id)
            ).values(version=99)
        )
        session.commit()
        with pytest.raises(ConflictError):
            product_repo.update(p)
        session.rollback()


class TestVersionResolution:
    def test_future_only_entity_has_no_current(self, session, product_repo) -> None:
        p = _product(effective_from=TODAY + timedelta(days=30))
        product_repo.add(p)
        session.commit()
        assert product_repo.get_current(T1, p.entity_id, TODAY) is None
        assert product_repo.list_current(T1, None, TODAY) == []

    def test_greatest_effective_is_current(self, session, product_repo) -> None:
        v1 = _product(effective_from=TODAY, code="P-1")
        v2 = _product(entity_id=v1.entity_id, code="P-2",
                      effective_from=TODAY + timedelta(days=30))
        product_repo.add(v1)
        product_repo.add(v2)
        session.commit()
        current = product_repo.get_current(T1, v1.entity_id, TODAY)
        assert current is not None and str(current.id) == str(v1.id)
        as_of_future = product_repo.get_current(
            T1, v1.entity_id, TODAY + timedelta(days=30),
        )
        assert as_of_future is not None and str(as_of_future.id) == str(v2.id)

    def test_retirement_falls_back_to_previous_active(self, session,
                                                     product_repo) -> None:
        # Historical earliest version (past effective) constructed directly —
        # .create() forbids past dates by design (Q11), but the repository
        # persists the row as valid history.
        v1 = BookProduct(
            id=BookProductId("hist-v1"), tenant_id=T1, entity_id="ent-hist",
            level_id=LEVEL, source_book_id="src-1", name="Hist",
            code=BookCode("P-H1"), display_order=1, scope_id=None,
            effective_from=TODAY - timedelta(days=5), status="ACTIVE",
        )
        v2 = _product(entity_id="ent-hist", code="P-H2", effective_from=TODAY,
                      name="Current")
        product_repo.add(v1)
        product_repo.add(v2)
        session.commit()
        assert str(product_repo.get_current(T1, "ent-hist", TODAY).id) == str(v2.id)
        v2.retire()
        product_repo.update(v2)
        session.commit()
        fallback = product_repo.get_current(T1, "ent-hist", TODAY)
        assert fallback is not None and str(fallback.id) == str(v1.id)

    def test_as_of_lookup(self, session, product_repo) -> None:
        v1 = _product(effective_from=TODAY + timedelta(days=10), code="P-1")
        product_repo.add(v1)
        session.commit()
        current = product_repo.get_current(
            T1, v1.entity_id, TODAY + timedelta(days=10),
        )
        assert current is not None and str(current.id) == str(v1.id)


class TestPackageRepository:
    def test_add_get_roundtrip(self, session, package_repo) -> None:
        k = _package()
        package_repo.add(k)
        session.commit()
        loaded = package_repo.get_by_id(str(k.id))
        assert loaded is not None and loaded.code == BookCode("K-1")

    def test_list_current_by_level(self, session, package_repo) -> None:
        k1 = _package(level_id="level-a", code="K-1")
        k2 = _package(level_id="level-b", code="K-2")
        package_repo.add(k1)
        package_repo.add(k2)
        session.commit()
        current = package_repo.list_current(T1, "level-a", TODAY)
        assert [k.code.value for k in current] == ["K-1"]

    def test_code_uniqueness(self, session, package_repo) -> None:
        package_repo.add(_package(code="K-1"))
        session.commit()
        assert package_repo.active_code_in_use(T1, "K-1") is True


class TestPackageItemRepository:
    def test_add_and_list(self, session, item_repo, product_repo) -> None:
        p = _product()
        product_repo.add(p)
        session.commit()
        item = BookPackageItem.create(
            tenant_id=T1, package_version_id="pkg-v1",
            product_entity_id=p.entity_id, product_version_id=str(p.id),
        )
        item_repo.add_all([item])
        session.commit()
        items = item_repo.list_by_package_version(T1, "pkg-v1")
        assert len(items) == 1
        assert items[0].product_version_id == str(p.id)

    def test_membership_unique_per_package_version(self, session, item_repo,
                                                  product_repo) -> None:
        p = _product()
        product_repo.add(p)
        session.commit()
        item = BookPackageItem.create(
            tenant_id=T1, package_version_id="pkg-v1",
            product_entity_id=p.entity_id, product_version_id=str(p.id),
        )
        item_repo.add_all([item])
        session.commit()
        with pytest.raises(IntegrityError):
            item_repo.add_all([item])
        session.rollback()

    def test_replace_for_future_version(self, session, item_repo, product_repo) -> None:
        p1 = _product(code="P-1")
        p2 = _product(code="P-2")
        product_repo.add(p1)
        product_repo.add(p2)
        session.commit()
        a = BookPackageItem.create(
            tenant_id=T1, package_version_id="pkg-f",
            product_entity_id=p1.entity_id, product_version_id=str(p1.id),
        )
        item_repo.add_all([a])
        session.commit()
        b = BookPackageItem.create(
            tenant_id=T1, package_version_id="pkg-f",
            product_entity_id=p2.entity_id, product_version_id=str(p2.id),
        )
        item_repo.replace_for_package_version(T1, "pkg-f", [b])
        session.commit()
        items = item_repo.list_by_package_version(T1, "pkg-f")
        assert [i.product_entity_id for i in items] == [p2.entity_id]


class TestHistoricalPreservationReload:
    """Mandatory scenario (TD §M) across a real DB reload: package v1 items
    still pin product v1 and its recorded data is unchanged after product v2 +
    package v2 are created and the session is reloaded."""

    def test_pinned_version_data_survives_reload(self, engine) -> None:
        s1 = Session(engine)
        try:
            source = _source()
            SqlAlchemyBookSourceBookRepository(s1, tenant_id=T1).add(source)
            s1.commit()
            src_id = str(source.id)

            pr = SqlAlchemyBookProductRepository(s1, tenant_id=T1)
            kr = SqlAlchemyBookPackageRepository(s1, tenant_id=T1)
            ir = SqlAlchemyBookPackageItemRepository(s1, tenant_id=T1)

            product_v1 = _product(source_book_id=src_id, code="P-V1",
                                  effective_from=TODAY, name="V1")
            pr.add(product_v1)
            package_v1 = _package(code="K-V1", effective_from=TODAY)
            kr.add(package_v1)
            ir.add_all([
                BookPackageItem.create(
                    tenant_id=T1, package_version_id=str(package_v1.id),
                    product_entity_id=product_v1.entity_id,
                    product_version_id=str(product_v1.id),
                )
            ])
            s1.commit()
            pinned_version_id = str(product_v1.id)
            pinned_entity_id = product_v1.entity_id
            package_v1_id = str(package_v1.id)

            # Later configuration: product v2 (new name + distinct code per
            # §B/§K.7) and package v2 — committed, then the session is dropped.
            product_v2 = _product(
                entity_id=pinned_entity_id, source_book_id=src_id,
                code="P-V2", effective_from=TODAY + timedelta(days=30),
                name="V2",
            )
            pr.add(product_v2)
            package_v2 = _package(
                entity_id=package_v1.entity_id, code="K-V2",
                effective_from=TODAY + timedelta(days=30),
            )
            kr.add(package_v2)
            ir.add_all([
                BookPackageItem.create(
                    tenant_id=T1, package_version_id=str(package_v2.id),
                    product_entity_id=product_v2.entity_id,
                    product_version_id=str(product_v2.id),
                )
            ])
            s1.commit()
        finally:
            s1.close()

        # --- reloaded session: history must be reproducible ---
        s2 = Session(engine)
        try:
            ir2 = SqlAlchemyBookPackageItemRepository(s2, tenant_id=T1)
            pr2 = SqlAlchemyBookProductRepository(s2, tenant_id=T1)

            v1_items = ir2.list_by_package_version(T1, package_v1_id)
            assert len(v1_items) == 1
            assert v1_items[0].product_version_id == pinned_version_id
            assert v1_items[0].product_entity_id == pinned_entity_id

            pinned_product = pr2.get_by_id(pinned_version_id)
            assert pinned_product is not None
            assert pinned_product.name == "V1"      # recorded facts unchanged
            assert pinned_product.code.value == "P-V1"

            # v2 exists as a separate, still-future version.
            v2 = pr2.get_current(T1, pinned_entity_id, TODAY + timedelta(days=30))
            assert v2 is not None and v2.name == "V2"

            # As-of today, V1 is still the current resolved version (no
            # automatic replacement — Q11).
            current = pr2.get_current(T1, pinned_entity_id, TODAY)
            assert current is not None and str(current.id) == pinned_version_id
        finally:
            s2.close()
