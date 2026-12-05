"""ADR-044 Phase 2 — Books configuration application layer (ratified TD).

Commands + handlers for source books, versioned book products/packages,
package composition and explicit retirement. Topic-scoped module (the
document_engine certificate/receipt-handler precedent) — commands and DTO
mapping live here rather than interleaving the shared program files.

Enforced semantics:
* Q4/Q5/Q6 — product/package belong to exactly ONE Level (ownership column);
  0..N per Level; bookless valid.
* Q11/TD §C — effective_from user-set, >= today, successor > current;
  prepare-ahead; deterministic current resolution; NO system-initiated
  replacement; explicit retirement with deterministic fallback.
* TD §D — versions with effective_from <= today are immutable; package
  composition pins the product version valid at composition time.
* Tenant isolation — every lookup same-tenant; references (Level, Scope,
  SourceBook, product entities) validated same-tenant.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal

from app.application.unit_of_work import UnitOfWork
from app.domains.program.entities.books import (
    BookPackage,
    BookPackageItem,
    BookProduct,
    BookSourceBook,
)
from app.domains.program.exceptions import InvalidBookConfigurationError
from app.domains.shared.result import Failure, Result
from app.infrastructure.persistence.program.book_repositories import (
    SqlAlchemyBookPackageItemRepository,
    SqlAlchemyBookPackageRepository,
    SqlAlchemyBookProductRepository,
    SqlAlchemyBookSourceBookRepository,
)


def _today() -> date:
    return datetime.now().date()


def _validation(message: str) -> Failure:
    return Failure(code="VALIDATION", message=message)


# ---------------------------------------------------------------------------
# Source books (Q-B1 minimum identity; Q-B2: no ISBN anywhere)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CreateSourceBookCommand:
    tenant_id: str
    title: str
    publisher_ref: str | None = None
    created_by: str | None = None


@dataclass(frozen=True)
class UpdateSourceBookCommand:
    tenant_id: str
    source_book_id: str
    title: str | None = None
    publisher_ref: str | None = None
    is_active: bool | None = None
    updated_by: str | None = None


class CreateSourceBookHandler:
    def __init__(
        self,
        repository: SqlAlchemyBookSourceBookRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._uow = uow

    def handle(self, command: CreateSourceBookCommand) -> Result[BookSourceBook, Failure]:
        try:
            book = BookSourceBook.create(
                tenant_id=command.tenant_id,
                title=command.title,
                publisher_ref=command.publisher_ref,
            )
        except InvalidBookConfigurationError as exc:
            return Result.failure(_validation(str(exc)))
        if self._repository.exists_identity(
            command.tenant_id, book.title, book.publisher_ref,
        ):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Source book '{book.title}'"
                        + (f" ({book.publisher_ref})" if book.publisher_ref else "")
                        + " already exists in tenant"
                    ),
                )
            )
        self._repository.add(book)
        self._uow.commit()
        return Result.success(book)


class UpdateSourceBookHandler:
    def __init__(
        self,
        repository: SqlAlchemyBookSourceBookRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._uow = uow

    def handle(self, command: UpdateSourceBookCommand) -> Result[BookSourceBook, Failure]:
        book = self._repository.get_by_id(command.source_book_id)
        if book is None or book.tenant_id != command.tenant_id:
            return Result.failure(
                Failure(code="NOT_FOUND", message="Source book not found in tenant")
            )
        changes: dict[str, object] = {}
        if command.title is not None:
            changes["title"] = command.title
        if command.publisher_ref is not None:
            changes["publisher_ref"] = command.publisher_ref
        # TD §I: renaming into the tenant-unique key (title, publisher_ref)
        # is a 409. Only the resulting identity matters, so the check runs
        # when the identity actually changes (excluding self).
        if changes:
            from typing import cast

            new_title = cast(str, changes["title"]).strip() if "title" in changes else book.title
            new_ref_raw = cast("str | None", changes.get("publisher_ref", book.publisher_ref))
            new_ref = new_ref_raw.strip() if new_ref_raw and new_ref_raw.strip() else None
            if (new_title, new_ref) != (book.title, book.publisher_ref) and self._repository.exists_identity(
                command.tenant_id, new_title, new_ref,
            ):
                return Result.failure(
                    Failure(
                        code="CONFLICT",
                        message=(
                            "Another source book with this title and publisher "
                            "reference already exists in the tenant"
                        ),
                    )
                )
        try:
            if changes:
                book.apply_update(changes)
            if command.is_active is True:
                book.activate()
            elif command.is_active is False:
                book.deactivate()
        except InvalidBookConfigurationError as exc:
            return Result.failure(_validation(str(exc)))
        self._repository.update(book)
        self._uow.commit()
        return Result.success(book)


# ---------------------------------------------------------------------------
# Book products (versioned; Q5)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CreateBookProductCommand:
    tenant_id: str
    level_id: str
    source_book_id: str
    name: str
    code: str
    display_order: int = 1
    scope_id: str | None = None
    effective_from: date = field(default_factory=_today)
    created_by: str | None = None


@dataclass(frozen=True)
class PrepareBookProductVersionCommand:
    tenant_id: str
    entity_id: str
    level_id: str
    source_book_id: str
    name: str
    code: str
    display_order: int = 1
    scope_id: str | None = None
    effective_from: date = field(default_factory=_today)
    created_by: str | None = None


@dataclass(frozen=True)
class RetireBookProductVersionCommand:
    tenant_id: str
    version_id: str
    retired_by: str | None = None


class _BooksReferenceValidator:
    """Same-tenant reference checks (Level/Scope via Phase-1 tables,
    SourceBook via the books tables) — repository-backed, no raw SQL."""

    def __init__(self, session) -> None:
        self._session = session

    def level_exists(self, tenant_id: str, level_id: str) -> bool:
        from sqlalchemy import select as _select

        from app.infrastructure.persistence.program.level_table import level_table

        row = self._session.execute(
            _select(level_table.c.id).where(
                level_table.c.tenant_id == tenant_id,
                level_table.c.id == level_id,
            ).limit(1)
        ).first()
        return row is not None

    def scope_belongs_to_level(
        self, tenant_id: str, scope_id: str, level_id: str,
    ) -> bool:
        from sqlalchemy import select as _select

        from app.infrastructure.persistence.program.scope_table import scope_table

        row = self._session.execute(
            _select(scope_table.c.id).where(
                scope_table.c.tenant_id == tenant_id,
                scope_table.c.id == scope_id,
                scope_table.c.level_id == level_id,
            ).limit(1)
        ).first()
        return row is not None


class CreateBookProductHandler:
    def __init__(
        self,
        repository: SqlAlchemyBookProductRepository,
        source_books: SqlAlchemyBookSourceBookRepository,
        uow: UnitOfWork,
        session,
    ) -> None:
        self._repository = repository
        self._source_books = source_books
        self._uow = uow
        self._validator = _BooksReferenceValidator(session)

    def _validate_references(
        self,
        command: CreateBookProductCommand | PrepareBookProductVersionCommand,
    ) -> Failure | None:
        if not self._validator.level_exists(command.tenant_id, command.level_id):
            return _validation("Referenced level not found in tenant")
        source = self._source_books.get_by_id(command.source_book_id)
        if source is None or source.tenant_id != command.tenant_id:
            return _validation("Referenced source book not found in tenant")
        if not source.is_active:
            return _validation(
                "Referenced source book is inactive — reactivate it before "
                "referencing it (retirement is the lifecycle, never deletion)"
            )
        if command.scope_id is not None and not self._validator.scope_belongs_to_level(
            command.tenant_id, command.scope_id, command.level_id,
        ):
            return _validation("Referenced scope does not belong to the product level")
        if self._repository.active_code_in_use(command.tenant_id, command.code):
            return Failure(
                code="CONFLICT",
                message=(
                    f"Book code '{command.code}' is already in use among ACTIVE "
                    f"versions in this tenant (§K.7)"
                ),
            )
        return None

    def handle(
        self, command: CreateBookProductCommand,
    ) -> Result[BookProduct, Failure]:
        entity_id = _new_entity_id()
        failure = self._validate_references(command)
        if failure is not None:
            return Result.failure(failure)
        try:
            product = BookProduct.create(
                tenant_id=command.tenant_id,
                entity_id=entity_id,
                level_id=command.level_id,
                source_book_id=command.source_book_id,
                name=command.name,
                code=command.code,
                display_order=command.display_order,
                scope_id=command.scope_id,
                effective_from=command.effective_from,
            )
        except InvalidBookConfigurationError as exc:
            return Result.failure(_validation(str(exc)))
        self._repository.add(product)
        self._uow.commit()
        return Result.success(product)


class PrepareBookProductVersionHandler:
    """TD §C: successor version — effective_from >= today AND strictly
    greater than the current version's effective_from; equal dates are
    structurally impossible (uq(tenant, entity, effective_from))."""

    def __init__(
        self,
        repository: SqlAlchemyBookProductRepository,
        source_books: SqlAlchemyBookSourceBookRepository,
        uow: UnitOfWork,
        session,
    ) -> None:
        self._repository = repository
        self._source_books = source_books
        self._uow = uow
        self._validator = _BooksReferenceValidator(session)

    def handle(
        self, command: PrepareBookProductVersionCommand,
    ) -> Result[BookProduct, Failure]:
        versions = self._repository.list_versions(
            command.tenant_id, command.entity_id,
        )
        if not versions:
            return Result.failure(
                Failure(code="NOT_FOUND", message="Book product not found in tenant")
            )
        current = self._repository.get_current(
            command.tenant_id, command.entity_id, _today(),
        )
        if command.effective_from < _today():
            return _validation_as_result(
                "effective_from must be today or a future date"
            )
        reference = current or max(versions, key=lambda v: v.effective_from)
        if command.effective_from <= reference.effective_from:
            return _validation_as_result(
                "New version effective_from must be later than the current "
                "version's (no backdating — ADR-044 Q11)"
            )
        if any(v.effective_from == command.effective_from for v in versions):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message="A version with this effective_from already exists",
                )
            )
        failure = self._validate(command)
        if failure is not None:
            return Result.failure(failure)
        try:
            product = BookProduct.create(
                tenant_id=command.tenant_id,
                entity_id=command.entity_id,
                level_id=command.level_id,
                source_book_id=command.source_book_id,
                name=command.name,
                code=command.code,
                display_order=command.display_order,
                scope_id=command.scope_id,
                effective_from=command.effective_from,
            )
        except InvalidBookConfigurationError as exc:
            return Result.failure(_validation(str(exc)))
        self._repository.add(product)
        self._uow.commit()
        return Result.success(product)

    def _validate(self, command: PrepareBookProductVersionCommand) -> Failure | None:
        if not self._validator.level_exists(command.tenant_id, command.level_id):
            return _validation("Referenced level not found in tenant")
        source = self._source_books.get_by_id(command.source_book_id)
        if source is None or source.tenant_id != command.tenant_id:
            return _validation("Referenced source book not found in tenant")
        if command.scope_id is not None and not self._validator.scope_belongs_to_level(
            command.tenant_id, command.scope_id, command.level_id,
        ):
            return _validation("Referenced scope does not belong to the product level")
        if self._repository.active_code_in_use(command.tenant_id, command.code):
            return Failure(
                code="CONFLICT",
                message=(
                    f"Book code '{command.code}' is already in use among ACTIVE "
                    f"versions in this tenant (§K.7)"
                ),
            )
        return None


class RetireBookProductVersionHandler:
    """Explicit retirement (TD §C.5): retired versions leave resolution;
    the previous ACTIVE version <= today becomes the deterministic fallback
    — resolution only, never an automatic replacement."""

    def __init__(
        self,
        repository: SqlAlchemyBookProductRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._uow = uow

    def handle(
        self, command: RetireBookProductVersionCommand,
    ) -> Result[BookProduct, Failure]:
        product = self._repository.get_by_id(command.version_id)
        if product is None or product.tenant_id != command.tenant_id:
            return Result.failure(
                Failure(code="NOT_FOUND", message="Product version not found in tenant")
            )
        try:
            product.retire()
        except InvalidBookConfigurationError as exc:
            return Result.failure(Failure(code="CONFLICT", message=str(exc)))
        self._repository.update(product)
        self._uow.commit()
        return Result.success(product)


def _validation_as_result(message: str) -> Result[BookProduct, Failure]:
    return Result.failure(_validation(message))


def _new_entity_id() -> str:
    import uuid

    return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# Book packages (versioned; Q6 + composition TD §E)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CreateBookPackageCommand:
    tenant_id: str
    level_id: str
    name: str
    code: str
    description: str | None = None
    display_order: int = 1
    price_amount: Decimal | None = None
    currency: str | None = None
    effective_from: date = field(default_factory=_today)
    product_entity_ids: list[str] = field(default_factory=list)
    created_by: str | None = None


@dataclass(frozen=True)
class PrepareBookPackageVersionCommand:
    tenant_id: str
    entity_id: str
    level_id: str
    name: str
    code: str
    description: str | None = None
    display_order: int = 1
    price_amount: Decimal | None = None
    currency: str | None = None
    effective_from: date = field(default_factory=_today)
    product_entity_ids: list[str] = field(default_factory=list)
    created_by: str | None = None


@dataclass(frozen=True)
class RetireBookPackageVersionCommand:
    tenant_id: str
    version_id: str
    retired_by: str | None = None


class _PackageCompositionBuilder:
    """TD §E: membership only (NO quantity — Q-B4 OPEN). Each item pins the
    product version valid at composition time; the product's current-
    resolved ACTIVE version must belong to the SAME Level as the package."""

    def __init__(
        self,
        products: SqlAlchemyBookProductRepository,
    ) -> None:
        self._products = products

    def build(
        self,
        tenant_id: str,
        package_level_id: str,
        package_version_id: str,
        product_entity_ids: list[str],
    ) -> Result[list[BookPackageItem], Failure]:
        seen: set[str] = set()
        items: list[BookPackageItem] = []
        for entity_id in product_entity_ids:
            if entity_id in seen:
                return Result.failure(
                    _validation(
                        "Duplicate product in package composition "
                        "(membership is once per product)"
                    )
                )
            seen.add(entity_id)
            current = self._products.get_current(tenant_id, entity_id, _today())
            if current is None:
                return Result.failure(
                    _validation(
                        f"Product {entity_id} has no current effective version "
                        "— it cannot be composed yet"
                    )
                )
            if current.level_id != package_level_id:
                return Result.failure(
                    _validation(
                        "Package composition is restricted to products of the "
                        "package's own Level (Q6)"
                    )
                )
            items.append(
                BookPackageItem.create(
                    tenant_id=tenant_id,
                    package_version_id=package_version_id,
                    product_entity_id=entity_id,
                    product_version_id=str(current.id),
                )
            )
        return Result.success(items)


class CreateBookPackageHandler:
    def __init__(
        self,
        repository: SqlAlchemyBookPackageRepository,
        items: SqlAlchemyBookPackageItemRepository,
        products: SqlAlchemyBookProductRepository,
        uow: UnitOfWork,
        session,
    ) -> None:
        self._repository = repository
        self._items = items
        self._products = products
        self._uow = uow
        self._validator = _BooksReferenceValidator(session)
        self._composition = _PackageCompositionBuilder(products)

    def handle(
        self, command: CreateBookPackageCommand,
    ) -> Result[tuple[BookPackage, list[BookPackageItem]], Failure]:
        entity_id = _new_entity_id()
        if not self._validator.level_exists(command.tenant_id, command.level_id):
            return Result.failure(_validation("Referenced level not found in tenant"))
        if self._repository.active_code_in_use(command.tenant_id, command.code):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Book code '{command.code}' is already in use among "
                        f"ACTIVE versions in this tenant (§K.7)"
                    ),
                )
            )
        try:
            package = BookPackage.create(
                tenant_id=command.tenant_id,
                entity_id=entity_id,
                level_id=command.level_id,
                name=command.name,
                code=command.code,
                description=command.description,
                display_order=command.display_order,
                price_amount=command.price_amount,
                currency=command.currency,
                effective_from=command.effective_from,
            )
        except InvalidBookConfigurationError as exc:
            return Result.failure(_validation(str(exc)))
        composition = self._composition.build(
            command.tenant_id, command.level_id, str(package.id),
            command.product_entity_ids,
        )
        if composition.is_failure:
            return composition  # type: ignore[return-value]
        self._repository.add(package)
        self._items.add_all(composition.unwrap())
        self._uow.commit()
        return Result.success((package, composition.unwrap()))


class PrepareBookPackageVersionHandler:
    def __init__(
        self,
        repository: SqlAlchemyBookPackageRepository,
        items: SqlAlchemyBookPackageItemRepository,
        products: SqlAlchemyBookProductRepository,
        uow: UnitOfWork,
        session,
    ) -> None:
        self._repository = repository
        self._items = items
        self._products = products
        self._uow = uow
        self._validator = _BooksReferenceValidator(session)
        self._composition = _PackageCompositionBuilder(products)

    def handle(
        self, command: PrepareBookPackageVersionCommand,
    ) -> Result[tuple[BookPackage, list[BookPackageItem]], Failure]:
        versions = self._repository.list_versions(
            command.tenant_id, command.entity_id,
        )
        if not versions:
            return Result.failure(
                Failure(code="NOT_FOUND", message="Book package not found in tenant")
            )
        current = self._repository.get_current(
            command.tenant_id, command.entity_id, _today(),
        )
        if command.effective_from < _today():
            return Result.failure(
                _validation("effective_from must be today or a future date")
            )
        reference = current or max(versions, key=lambda v: v.effective_from)
        if command.effective_from <= reference.effective_from:
            return Result.failure(
                _validation(
                    "New version effective_from must be later than the current "
                    "version's (no backdating — ADR-044 Q11)"
                )
            )
        if any(v.effective_from == command.effective_from for v in versions):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message="A version with this effective_from already exists",
                )
            )
        if not self._validator.level_exists(command.tenant_id, command.level_id):
            return Result.failure(_validation("Referenced level not found in tenant"))
        if self._repository.active_code_in_use(command.tenant_id, command.code):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Book code '{command.code}' is already in use among "
                        f"ACTIVE versions in this tenant (§K.7)"
                    ),
                )
            )
        try:
            package = BookPackage.create(
                tenant_id=command.tenant_id,
                entity_id=command.entity_id,
                level_id=command.level_id,
                name=command.name,
                code=command.code,
                description=command.description,
                display_order=command.display_order,
                price_amount=command.price_amount,
                currency=command.currency,
                effective_from=command.effective_from,
            )
        except InvalidBookConfigurationError as exc:
            return Result.failure(_validation(str(exc)))
        composition = self._composition.build(
            command.tenant_id, command.level_id, str(package.id),
            command.product_entity_ids,
        )
        if composition.is_failure:
            return composition  # type: ignore[return-value]
        self._repository.add(package)
        self._items.add_all(composition.unwrap())
        self._uow.commit()
        return Result.success((package, composition.unwrap()))


class RetireBookPackageVersionHandler:
    def __init__(
        self,
        repository: SqlAlchemyBookPackageRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._uow = uow

    def handle(
        self, command: RetireBookPackageVersionCommand,
    ) -> Result[BookPackage, Failure]:
        package = self._repository.get_by_id(command.version_id)
        if package is None or package.tenant_id != command.tenant_id:
            return Result.failure(
                Failure(code="NOT_FOUND", message="Package version not found in tenant")
            )
        try:
            package.retire()
        except InvalidBookConfigurationError as exc:
            return Result.failure(Failure(code="CONFLICT", message=str(exc)))
        self._repository.update(package)
        self._uow.commit()
        return Result.success(package)
