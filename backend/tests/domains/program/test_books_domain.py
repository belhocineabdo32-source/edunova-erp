"""ADR-044 Phase 2 — domain tests for the Books Configuration aggregates.

Pure-Python (no DB, no framework), following the Phase-1 domain-test
convention. Covers: source-book identity invariants; product/package
version invariants; effective dating (Q11/TD §C); retirement (TD §C.5);
immutability of effective versions (TD §D); membership-only
BookPackageItem (Q-B4 OPEN — no quantity); and the mandatory
historical-preservation scenario (TD §M) at the domain level (pinned
product version ids survive later version creation).
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from app.domains.program.entities.books import (
    ACTIVE,
    RETIRED,
    BookPackage,
    BookPackageItem,
    BookProduct,
    BookSourceBook,
    _today,
)
from app.domains.program.exceptions import InvalidBookConfigurationError
from app.domains.program.value_objects.book_code import BookCode

# The domain validates effective dates against its own clock (_today(),
# local date). Deriving TODAY from UTC instead makes the suite fail between
# local midnight and UTC midnight.
TODAY = _today()
TOMORROW = TODAY + timedelta(days=1)
LATER = TODAY + timedelta(days=30)


def _product(*, entity_id: str | None = None, code: str = "P-1",
             effective_from: date = TODAY, level_id: str = "level-1",
             source_book_id: str = "src-1", name: str = "Alpha", **kw) -> BookProduct:
    return BookProduct.create(
        tenant_id="t1", level_id=level_id, source_book_id=source_book_id,
        name=name, code=code, effective_from=effective_from,
        entity_id=entity_id, **kw,
    )


def _package(*, entity_id: str | None = None, code: str = "K-1",
             effective_from: date = TODAY, level_id: str = "level-1",
             name: str = "Package", **kw) -> BookPackage:
    return BookPackage.create(
        tenant_id="t1", level_id=level_id, name=name, code=code,
        effective_from=effective_from, entity_id=entity_id, **kw,
    )


class TestBookSourceBookCreate:
    def test_create_defaults(self) -> None:
        book = BookSourceBook.create(tenant_id="t1", title="MAS Level 1")
        assert book.is_active is True
        assert book.publisher_ref is None
        assert str(book.id)
        assert book.version == 1

    def test_blank_title_rejected(self) -> None:
        with pytest.raises(InvalidBookConfigurationError):
            BookSourceBook.create(tenant_id="t1", title="   ")

    def test_title_too_long_rejected(self) -> None:
        with pytest.raises(InvalidBookConfigurationError):
            BookSourceBook.create(tenant_id="t1", title="X" * 201)

    def test_publisher_ref_normalized(self) -> None:
        book = BookSourceBook.create(tenant_id="t1", title="B", publisher_ref="  Pub  ")
        assert book.publisher_ref == "Pub"

    def test_publisher_ref_blank_becomes_none(self) -> None:
        book = BookSourceBook.create(tenant_id="t1", title="B", publisher_ref="   ")
        assert book.publisher_ref is None

    def test_publisher_ref_too_long_rejected(self) -> None:
        with pytest.raises(InvalidBookConfigurationError):
            BookSourceBook.create(tenant_id="t1", title="B", publisher_ref="X" * 201)


class TestBookSourceBookLifecycle:
    def test_update_title(self) -> None:
        book = BookSourceBook.create(tenant_id="t1", title="Old")
        v = book.version
        book.apply_update({"title": "New"})
        assert book.title == "New"
        assert book.version == v + 1

    def test_update_unknown_field_rejected(self) -> None:
        book = BookSourceBook.create(tenant_id="t1", title="B")
        with pytest.raises(InvalidBookConfigurationError):
            book.apply_update({"is_active": False})  # not a mutable detail

    def test_deactivate_then_activate(self) -> None:
        book = BookSourceBook.create(tenant_id="t1", title="B")
        book.deactivate()
        assert book.is_active is False
        book.activate()
        assert book.is_active is True


class TestBookProductCreate:
    def test_defaults(self) -> None:
        p = _product()
        assert p.status == ACTIVE
        assert p.display_order == 1
        assert p.scope_id is None
        assert p.entity_id
        assert p.code.value == "P-1"
        assert p.is_effective() is True  # effective_from today

    def test_name_empty_rejected(self) -> None:
        with pytest.raises(InvalidBookConfigurationError):
            _product(name="")

    def test_name_too_long_rejected(self) -> None:
        with pytest.raises(InvalidBookConfigurationError):
            _product(name="X" * 101)

    def test_display_order_zero_rejected(self) -> None:
        with pytest.raises(InvalidBookConfigurationError):
            _product(display_order=0)

    def test_past_effective_from_rejected(self) -> None:
        with pytest.raises(InvalidBookConfigurationError):
            _product(effective_from=TODAY - timedelta(days=1))

    def test_future_effective_is_prepared_not_effective(self) -> None:
        p = _product(effective_from=LATER)
        assert p.is_effective() is False
        assert p.is_current_resolution() is False


class TestBookProductLifecycle:
    def test_retire(self) -> None:
        p = _product()
        v = p.version
        p.retire()
        assert p.status == RETIRED
        assert p.version == v + 1

    def test_cannot_retire_twice(self) -> None:
        p = _product()
        p.retire()
        with pytest.raises(InvalidBookConfigurationError):
            p.retire()

    def test_future_version_is_mutable(self) -> None:
        p = _product(effective_from=LATER)
        p.apply_update({"name": "Beta"})
        assert p.name == "Beta"

    def test_effective_version_is_immutable(self) -> None:
        p = _product(effective_from=TODAY)
        with pytest.raises(InvalidBookConfigurationError):
            p.apply_update({"name": "Beta"})

    def test_update_unknown_field_rejected(self) -> None:
        p = _product(effective_from=LATER)
        with pytest.raises(InvalidBookConfigurationError):
            p.apply_update({"status": RETIRED})


class TestBookPackageLifecycle:
    def test_create_defaults(self) -> None:
        k = _package()
        assert k.status == ACTIVE
        assert k.description is None
        assert k.display_order == 1

    def test_description_too_long_rejected(self) -> None:
        with pytest.raises(InvalidBookConfigurationError):
            _package(description="X" * 256)

    def test_past_effective_rejected(self) -> None:
        with pytest.raises(InvalidBookConfigurationError):
            _package(effective_from=TODAY - timedelta(days=1))

    def test_future_version_mutable_effective_immutable(self) -> None:
        future = _package(effective_from=LATER)
        future.apply_update({"description": "d"})
        assert future.description == "d"
        now = _package(effective_from=TODAY)
        with pytest.raises(InvalidBookConfigurationError):
            now.apply_update({"description": "d"})

    def test_retire(self) -> None:
        k = _package()
        k.retire()
        assert k.status == RETIRED
        with pytest.raises(InvalidBookConfigurationError):
            k.retire()


class TestBookPackageItemMembershipOnly:
    def test_item_pins_product_version(self) -> None:
        product = _product()
        item = BookPackageItem.create(
            tenant_id="t1", package_version_id="pkg-v1",
            product_entity_id=product.entity_id,
            product_version_id=str(product.id),
        )
        assert item.product_version_id == str(product.id)
        assert item.product_entity_id == product.entity_id
        # Q-B4: NO quantity field — membership-only representation.
        assert not hasattr(item, "quantity")


class TestBookCode:
    def test_valid(self) -> None:
        assert BookCode("MAS-1").value == "MAS-1"

    def test_empty_rejected(self) -> None:
        with pytest.raises(ValueError):
            BookCode("")

    def test_too_long_rejected(self) -> None:
        with pytest.raises(ValueError):
            BookCode("X" * 21)


class TestHistoricalPreservationDomain:
    """Mandatory scenario (TD §M) at the domain level: package v1 pins
    product v1; creating product v2 + package v2 never alters what v1 pins."""

    def test_pinned_version_ids_survive_later_versions(self) -> None:
        product_v1 = _product(effective_from=TODAY)
        package_v1 = _package(effective_from=TODAY)
        item_v1 = BookPackageItem.create(
            tenant_id="t1",
            package_version_id=str(package_v1.id),
            product_entity_id=product_v1.entity_id,
            product_version_id=str(product_v1.id),
        )

        # Successor versions are NEW rows with NEW version ids and (per the
        # ratified §B partial index) a distinct operational code.
        product_v2 = _product(
            entity_id=product_v1.entity_id, code="P-2",
            effective_from=TOMORROW, name="Alpha 2",
        )
        _package(
            entity_id=package_v1.entity_id, code="K-2",
            effective_from=TOMORROW,
        )

        # v1's item still pins product v1's version id — the pin is concrete
        # and closed over at composition time; later versions cannot change it.
        assert item_v1.product_version_id == str(product_v1.id)
        assert item_v1.product_version_id != str(product_v2.id)
        # v1's own recorded facts are unchanged (immutability of the pinned row).
        assert product_v1.name == "Alpha"
        assert product_v1.code.value == "P-1"
