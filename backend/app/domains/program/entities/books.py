"""ADR-044 Phase 2 — Books configuration domain entities (ratified TD §A).

* BookSourceBook — Publisher Source Book (Q-B1 minimum identity: title +
  optional free-text publisher ref; no other metadata; NO ISBN — Q-B2).
* BookProduct — School Operational Book Product VERSION row (one row = one
  version of a logical entity). Belongs to exactly ONE Level (Q5), references
  exactly ONE source book; carries operational facts only.
* BookPackage — commercial grouping of products for ONE Level (Q6); one row =
  one version.
* BookPackageItem — membership only (TD [TD] choice; Q-B4 quantity remains
  OPEN — NO quantity column).

Effective dating (Q11/TD §C): user-set ``effective_from`` on product/package
version rows; deterministic current resolution = greatest effective_from ≤
today among ACTIVE versions; retirement explicit (fallback = previous ACTIVE
version — deterministic resolution, NOT automatic replacement); versions with
effective_from ≤ today are IMMUTABLE (TD §D).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from app.domains.program.exceptions import InvalidBookConfigurationError
from app.domains.program.identifiers import (
    BookPackageId,
    BookProductId,
    BookSourceBookId,
)
from app.domains.program.value_objects.book_code import BookCode
from app.domains.shared.aggregate_root import AggregateRoot

ACTIVE = "ACTIVE"
RETIRED = "RETIRED"

_MUTABLE_SOURCE_BOOK = frozenset({"title", "publisher_ref", "resource_type", "cefr"})
# a future version (effective_from > today) may be edited until its date
_MUTABLE_PRODUCT = frozenset(
    {"level_id", "name", "code", "display_order", "scope_id"}
)
_MUTABLE_PACKAGE = frozenset(
    {
        "level_id",
        "name",
        "code",
        "description",
        "display_order",
        "price_amount",
        "currency",
    }
)


def _today() -> date:
    return datetime.now().date()


@dataclass(kw_only=True)
class BookSourceBook(AggregateRoot[BookSourceBookId]):
    """Publisher Source Book — identity facts only (never operational)."""

    tenant_id: str
    title: str
    publisher_ref: str | None = None
    resource_type: str | None = None
    cefr: str | None = None
    is_active: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        title: str,
        publisher_ref: str | None = None,
        resource_type: str | None = None,
        cefr: str | None = None,
        source_book_id: BookSourceBookId | None = None,
    ) -> BookSourceBook:
        return BookSourceBook(
            id=source_book_id or BookSourceBookId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            title=_validated_title(title),
            publisher_ref=_normalized_publisher_ref(publisher_ref),
            resource_type=_normalized_publisher_ref(resource_type),
            cefr=_normalized_publisher_ref(cefr),
        )

    def apply_update(self, changes: dict[str, Any]) -> None:
        unknown = set(changes) - _MUTABLE_SOURCE_BOOK
        if unknown:
            raise InvalidBookConfigurationError(
                f"Unsupported source-book fields: {sorted(unknown)}"
            )
        if "title" in changes:
            changes = dict(changes)
            changes["title"] = _validated_title(changes["title"])
        if "publisher_ref" in changes:
            changes = dict(changes)
            changes["publisher_ref"] = _normalized_publisher_ref(
                changes["publisher_ref"]
            )
        for field_name, new_value in changes.items():
            if getattr(self, field_name) != new_value:
                setattr(self, field_name, new_value)
                self._increment_version()

    def activate(self) -> None:
        if not self.is_active:
            self.is_active = True
            self._increment_version()

    def deactivate(self) -> None:
        """Soft retire — source books are never deleted (references preserved)."""
        if self.is_active:
            self.is_active = False
            self._increment_version()


def _validated_title(title: str) -> str:
    if not title or not title.strip():
        raise InvalidBookConfigurationError("Source book title must not be empty")
    if len(title) > 200:
        raise InvalidBookConfigurationError(
            "Source book title must be at most 200 characters"
        )
    return title.strip()


def _normalized_publisher_ref(publisher_ref: str | None) -> str | None:
    """``None``/blank → None (stored as ''; the tenant-unique key uses the
    normalized empty string so uniqueness is deterministic across dialects)."""
    if publisher_ref is None or not publisher_ref.strip():
        return None
    if len(publisher_ref) > 200:
        raise InvalidBookConfigurationError(
            "publisher_ref must be at most 200 characters"
        )
    return publisher_ref.strip()


@dataclass(kw_only=True)
class BookProduct(AggregateRoot[BookProductId]):
    """One VERSION of a logical operational product (``entity_id`` groups the
    versions). Q5: belongs to exactly ONE Level; references ONE source book."""

    tenant_id: str
    entity_id: str
    level_id: str
    source_book_id: str
    name: str
    code: BookCode
    display_order: int = 1
    scope_id: str | None = None
    effective_from: date
    status: str = ACTIVE
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    def __post_init__(self) -> None:
        if not self.name or len(self.name) > 100:
            raise InvalidBookConfigurationError(
                "Product name must be 1..100 characters"
            )
        if self.display_order < 1:
            raise InvalidBookConfigurationError("display_order must be >= 1")
        if self.status not in (ACTIVE, RETIRED):
            raise InvalidBookConfigurationError(
                f"Unsupported product status {self.status!r}"
            )

    @staticmethod
    def create(
        *,
        tenant_id: str,
        level_id: str,
        source_book_id: str,
        name: str,
        code: str,
        display_order: int = 1,
        scope_id: str | None = None,
        effective_from: date,
        entity_id: str | None = None,
        product_id: BookProductId | None = None,
    ) -> BookProduct:
        if effective_from < _today():
            raise InvalidBookConfigurationError(
                "effective_from must be today or a future date"
            )
        return BookProduct(
            id=product_id or BookProductId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            entity_id=entity_id or str(uuid.uuid4()),
            level_id=level_id,
            source_book_id=source_book_id,
            name=name,
            code=BookCode(code),
            display_order=display_order,
            scope_id=scope_id,
            effective_from=effective_from,
            status=ACTIVE,
        )

    def is_effective(self) -> bool:
        """TD §D: versions with effective_from ≤ today are immutable."""
        return self.effective_from <= _today()

    def is_current_resolution(self) -> bool:
        return self.status == ACTIVE and self.effective_from <= _today()

    def retire(self) -> None:
        """Explicit retirement (deterministic fallback = previous ACTIVE
        version ≤ today — resolution only, never system-initiated)."""
        if self.status != ACTIVE:
            raise InvalidBookConfigurationError(
                f"Cannot retire a product version in state {self.status}"
            )
        self.status = RETIRED
        self._increment_version()

    def apply_update(self, changes: dict[str, Any]) -> None:
        if self.is_effective():
            raise InvalidBookConfigurationError(
                "Effective product versions are immutable — prepare a new "
                "version instead (ADR-044 Q11/Q12)"
            )
        unknown = set(changes) - _MUTABLE_PRODUCT
        if unknown:
            raise InvalidBookConfigurationError(
                f"Unsupported product fields: {sorted(unknown)}"
            )
        changes = dict(changes)
        if "code" in changes:
            changes["code"] = BookCode(changes["code"])
        for field_name, new_value in changes.items():
            if getattr(self, field_name) != new_value:
                setattr(self, field_name, new_value)
                self._increment_version()
        self.__post_init__()


@dataclass(kw_only=True)
class BookPackage(AggregateRoot[BookPackageId]):
    """One VERSION of a logical package (``entity_id`` groups versions).
    Q6: belongs to exactly ONE Level; groups products of that same Level."""

    tenant_id: str
    entity_id: str
    level_id: str
    name: str
    code: BookCode
    description: str | None = None
    display_order: int = 1
    # S4 (F-DP-03) — the package price lives on the VERSION row so a new
    # version can carry a new price without rewriting history. ``None``
    # means "not priced"; a priced version always carries its currency.
    price_amount: Decimal | None = None
    currency: str | None = None
    effective_from: date
    status: str = ACTIVE
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    def __post_init__(self) -> None:
        if not self.name or len(self.name) > 100:
            raise InvalidBookConfigurationError(
                "Package name must be 1..100 characters"
            )
        if self.description and len(self.description) > 255:
            raise InvalidBookConfigurationError(
                "description must be at most 255 characters"
            )
        if self.display_order < 1:
            raise InvalidBookConfigurationError("display_order must be >= 1")
        if self.status not in (ACTIVE, RETIRED):
            raise InvalidBookConfigurationError(
                f"Unsupported package status {self.status!r}"
            )
        if self.price_amount is not None and self.price_amount < 0:
            raise InvalidBookConfigurationError(
                "Package price cannot be negative"
            )
        if self.price_amount is not None and not (self.currency or "").strip():
            raise InvalidBookConfigurationError(
                "A priced package version must carry its currency"
            )
        if self.price_amount is None and self.currency is not None:
            raise InvalidBookConfigurationError(
                "Currency cannot be set without a package price"
            )

    @staticmethod
    def create(
        *,
        tenant_id: str,
        level_id: str,
        name: str,
        code: str,
        description: str | None = None,
        display_order: int = 1,
        price_amount: Decimal | None = None,
        currency: str | None = None,
        effective_from: date,
        entity_id: str | None = None,
        package_id: BookPackageId | None = None,
    ) -> BookPackage:
        if effective_from < _today():
            raise InvalidBookConfigurationError(
                "effective_from must be today or a future date"
            )
        return BookPackage(
            id=package_id or BookPackageId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            entity_id=entity_id or str(uuid.uuid4()),
            level_id=level_id,
            name=name,
            code=BookCode(code),
            description=description,
            display_order=display_order,
            price_amount=price_amount,
            currency=(currency.strip().upper() if currency else None),
            effective_from=effective_from,
            status=ACTIVE,
        )

    def is_effective(self) -> bool:
        return self.effective_from <= _today()

    def is_current_resolution(self) -> bool:
        return self.status == ACTIVE and self.effective_from <= _today()

    def retire(self) -> None:
        if self.status != ACTIVE:
            raise InvalidBookConfigurationError(
                f"Cannot retire a package version in state {self.status}"
            )
        self.status = RETIRED
        self._increment_version()

    def apply_update(self, changes: dict[str, Any]) -> None:
        if self.is_effective():
            raise InvalidBookConfigurationError(
                "Effective package versions are immutable — prepare a new "
                "version instead (ADR-044 Q11/Q12)"
            )
        unknown = set(changes) - _MUTABLE_PACKAGE
        if unknown:
            raise InvalidBookConfigurationError(
                f"Unsupported package fields: {sorted(unknown)}"
            )
        changes = dict(changes)
        if "code" in changes:
            changes["code"] = BookCode(changes["code"])
        for field_name, new_value in changes.items():
            if getattr(self, field_name) != new_value:
                setattr(self, field_name, new_value)
                self._increment_version()
        self.__post_init__()


@dataclass(kw_only=True)
class BookPackageItem:
    """Membership row: package VERSION → product entity, pinning the product
    VERSION valid at composition time (TD §E — historical preservation).
    No quantity (Q-B4 OPEN)."""

    id: str
    tenant_id: str
    package_version_id: str
    product_entity_id: str
    product_version_id: str
    created_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        package_version_id: str,
        product_entity_id: str,
        product_version_id: str,
    ) -> BookPackageItem:
        return BookPackageItem(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            package_version_id=package_version_id,
            product_entity_id=product_entity_id,
            product_version_id=product_version_id,
        )
