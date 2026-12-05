"""ADR-044 Phase 2 — tenant-scoped Books repositories (TD §B/§C).

Resolution semantics (TD §C.3): the CURRENT version of a logical entity is
the row with ``status='ACTIVE'`` and the greatest ``effective_from <= as_of``
(default today). Commit-free (UoW-owned), version-guarded, mapping inline
(document_engine repository convention).
"""
from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import Table, func, select
from sqlalchemy.orm import Session

from app.domains.program.entities.books import (
    ACTIVE,
    BookPackage,
    BookPackageItem,
    BookProduct,
    BookSourceBook,
)
from app.domains.program.identifiers import (
    BookPackageId,
    BookProductId,
    BookSourceBookId,
)
from app.domains.program.value_objects.book_code import BookCode
from app.infrastructure.persistence.program.books_tables import (
    book_package_items_table,
    book_packages_table,
    book_products_table,
    book_source_books_table,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _today() -> date:
    return _now().date()


class SqlAlchemyBookSourceBookRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is None:
            return query
        return query.where(book_source_books_table.c.tenant_id == self._tenant_id)

    def add(self, book: BookSourceBook) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            book_source_books_table.insert().values(
                id=str(book.id), school_id=self._tenant_id,
                tenant_id=book.tenant_id, title=book.title,
                # ''-normalization (TD §B): the tenant-unique key must be
                # deterministic across PG/SQLite — absent publisher ref is
                # stored as '' so NULLS-distinct semantics never apply.
                publisher_ref=book.publisher_ref or "",
                resource_type=book.resource_type, cefr=book.cefr,
                is_active=book.is_active,
                created_at=book.created_at or now, created_by=book.created_by,
                updated_at=book.updated_at or now, updated_by=book.updated_by,
                version=book.version,
            )
        )

    def update(self, book: BookSourceBook) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        result = self._session.execute(
            book_source_books_table.update()
            .where(book_source_books_table.c.id == str(book.id))
            .where(book_source_books_table.c.tenant_id == self._tenant_id)
            .where(book_source_books_table.c.version == book._base_version)
            .values(
                title=book.title, publisher_ref=book.publisher_ref or "",
                resource_type=book.resource_type, cefr=book.cefr,
                is_active=book.is_active, updated_at=_now(),
                updated_by=book.updated_by, version=book.version,
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            from app.domains.shared.exceptions import ConflictError

            raise ConflictError(
                entity_type="BookSourceBook",
                detail="Source book was modified by another transaction",
            )
        book._base_version = book.version

    def get_by_id(self, source_book_id: str) -> BookSourceBook | None:
        row = self._session.execute(
            self._scoped(
                select(book_source_books_table).where(
                    book_source_books_table.c.id == source_book_id
                )
            )
        ).mappings().first()
        return self._row_to_entity(row) if row else None

    def exists_identity(
        self, tenant_id: str, title: str, publisher_ref: str | None,
    ) -> bool:
        row = self._session.execute(
            select(book_source_books_table.c.id).where(
                book_source_books_table.c.tenant_id == tenant_id,
                book_source_books_table.c.title == title,
                func.coalesce(book_source_books_table.c.publisher_ref, "")
                == (publisher_ref or ""),
            ).limit(1)
        ).first()
        return row is not None

    def list_by_tenant(
        self, tenant_id: str, include_inactive: bool = False,
    ) -> list[BookSourceBook]:
        query = select(book_source_books_table).where(
            book_source_books_table.c.tenant_id == tenant_id
        ).order_by(book_source_books_table.c.title)
        if not include_inactive:
            query = query.where(book_source_books_table.c.is_active.is_(True))
        rows = self._session.execute(query).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> BookSourceBook:
        b = BookSourceBook(
            id=BookSourceBookId(row["id"]), tenant_id=row["tenant_id"],
            title=row["title"], publisher_ref=row["publisher_ref"] or None,
            resource_type=row["resource_type"] or None,
            cefr=row["cefr"] or None,
            is_active=row["is_active"],
            created_at=row["created_at"], created_by=row["created_by"],
            updated_at=row["updated_at"], updated_by=row["updated_by"],
        )
        b._version = row["version"]
        b._base_version = row["version"]
        return b


class _VersionRepositoryMixin:
    """Shared versioned-product/package persistence (TD §C)."""

    _session: Session
    _tenant_id: str | None
    table: Table  # set by the concrete repository

    @staticmethod
    def _row_to_entity(row):  # overridden by the concrete repositories
        raise NotImplementedError

    def _scoped(self, query):
        if self._tenant_id is None:
            return query
        return query.where(self.table.c.tenant_id == self._tenant_id)

    def _current_subquery(self, tenant_id: str, as_of: date):
        """One row per entity: greatest effective_from ≤ as_of among ACTIVE
        (tenant-scoped — the entity ids are UUIDs, but the subquery should be
        strict per TD §K.1)."""
        return (
            select(
                self.table.c.entity_id.label("entity_id"),
                func.max(self.table.c.effective_from).label("max_eff"),
            )
            .where(
                self.table.c.tenant_id == tenant_id,
                self.table.c.status == ACTIVE,
                self.table.c.effective_from <= as_of,
            )
            .group_by(self.table.c.entity_id)
            .subquery()
        )

    def list_current(
        self, tenant_id: str, level_id: str | None,
        as_of: date, scope_id: str | None = None,
    ):
        sq = self._current_subquery(tenant_id, as_of)
        query = (
            select(self.table)
            .join(
                sq,
                (self.table.c.entity_id == sq.c.entity_id)
                & (self.table.c.effective_from == sq.c.max_eff),
            )
            .where(self.table.c.tenant_id == tenant_id)
            .order_by(self.table.c.display_order, self.table.c.code)
        )
        if level_id is not None:
            query = query.where(self.table.c.level_id == level_id)
        if scope_id is not None and "scope_id" in self.table.c:
            query = query.where(self.table.c.scope_id == scope_id)
        rows = self._session.execute(self._scoped(query)).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    def list_versions(self, tenant_id: str, entity_id: str):
        rows = self._session.execute(
            self._scoped(
                select(self.table)
                .where(
                    self.table.c.tenant_id == tenant_id,
                    self.table.c.entity_id == entity_id,
                )
                .order_by(self.table.c.effective_from)
            )
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    def get_by_id(self, version_id: str):
        row = self._session.execute(
            self._scoped(
                select(self.table).where(self.table.c.id == version_id)
            )
        ).mappings().first()
        return self._row_to_entity(row) if row else None

    def get_current(self, tenant_id: str, entity_id: str, as_of: date):
        rows = self.list_versions(tenant_id, entity_id)
        candidates = [
            r for r in rows
            if r.status == ACTIVE and r.effective_from <= as_of
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda r: r.effective_from)

    def active_code_in_use(self, tenant_id: str, code: str) -> bool:
        """Ratified §K.7: an operational code is unique per tenant among
        ACTIVE versions — ANY ACTIVE version (including the logical entity's
        own current version) holding the code conflicts. A successor version
        must use a different code or be prepared after the current version is
        retired (TD §B partial index + §C.5 fallback resolution)."""
        row = self._session.execute(
            select(self.table.c.id).where(
                self.table.c.tenant_id == tenant_id,
                self.table.c.code == code,
                self.table.c.status == ACTIVE,
            ).limit(1)
        ).first()
        return row is not None


class SqlAlchemyBookProductRepository(_VersionRepositoryMixin):
    table = book_products_table

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, product: BookProduct) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            book_products_table.insert().values(
                id=str(product.id), entity_id=product.entity_id,
                school_id=self._tenant_id, tenant_id=product.tenant_id,
                level_id=product.level_id, source_book_id=product.source_book_id,
                name=product.name, code=product.code.value,
                display_order=product.display_order, scope_id=product.scope_id,
                effective_from=product.effective_from, status=product.status,
                created_at=product.created_at or now, created_by=product.created_by,
                updated_at=product.updated_at or now, updated_by=product.updated_by,
                version=product.version,
            )
        )
        product._base_version = product.version

    def update(self, product: BookProduct) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        result = self._session.execute(
            book_products_table.update()
            .where(book_products_table.c.id == str(product.id))
            .where(book_products_table.c.tenant_id == self._tenant_id)
            .where(book_products_table.c.version == product._base_version)
            .values(
                level_id=product.level_id,
                source_book_id=product.source_book_id,
                name=product.name, code=product.code.value,
                display_order=product.display_order, scope_id=product.scope_id,
                status=product.status,
                updated_at=_now(), updated_by=product.updated_by,
                version=product.version,
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            from app.domains.shared.exceptions import ConflictError

            raise ConflictError(
                entity_type="BookProduct",
                detail="Product version was modified by another transaction",
            )
        product._base_version = product.version

    @staticmethod
    def _row_to_entity(row) -> BookProduct:
        p = BookProduct(
            id=BookProductId(row["id"]), tenant_id=row["tenant_id"],
            entity_id=row["entity_id"], level_id=row["level_id"],
            source_book_id=row["source_book_id"], name=row["name"],
            code=BookCode(row["code"]), display_order=row["display_order"],
            scope_id=row["scope_id"], effective_from=row["effective_from"],
            status=row["status"],
            created_at=row["created_at"], created_by=row["created_by"],
            updated_at=row["updated_at"], updated_by=row["updated_by"],
        )
        p._version = row["version"]
        p._base_version = row["version"]
        return p


class SqlAlchemyBookPackageRepository(_VersionRepositoryMixin):
    table = book_packages_table

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, package: BookPackage) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            book_packages_table.insert().values(
                id=str(package.id), entity_id=package.entity_id,
                school_id=self._tenant_id, tenant_id=package.tenant_id,
                level_id=package.level_id, name=package.name,
                code=package.code.value, description=package.description,
                display_order=package.display_order,
                price_amount=package.price_amount,
                currency=package.currency,
                effective_from=package.effective_from, status=package.status,
                created_at=package.created_at or now, created_by=package.created_by,
                updated_at=package.updated_at or now, updated_by=package.updated_by,
                version=package.version,
            )
        )
        package._base_version = package.version

    def update(self, package: BookPackage) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        result = self._session.execute(
            book_packages_table.update()
            .where(book_packages_table.c.id == str(package.id))
            .where(book_packages_table.c.tenant_id == self._tenant_id)
            .where(book_packages_table.c.version == package._base_version)
            .values(
                level_id=package.level_id, name=package.name,
                code=package.code.value, description=package.description,
                display_order=package.display_order, status=package.status,
                price_amount=package.price_amount,
                currency=package.currency,
                updated_at=_now(), updated_by=package.updated_by,
                version=package.version,
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            from app.domains.shared.exceptions import ConflictError

            raise ConflictError(
                entity_type="BookPackage",
                detail="Package version was modified by another transaction",
            )
        package._base_version = package.version

    @staticmethod
    def _row_to_entity(row) -> BookPackage:
        p = BookPackage(
            id=BookPackageId(row["id"]), tenant_id=row["tenant_id"],
            entity_id=row["entity_id"], level_id=row["level_id"],
            name=row["name"], code=BookCode(row["code"]),
            description=row["description"], display_order=row["display_order"],
            price_amount=row["price_amount"], currency=row["currency"],
            effective_from=row["effective_from"], status=row["status"],
            created_at=row["created_at"], created_by=row["created_by"],
            updated_at=row["updated_at"], updated_by=row["updated_by"],
        )
        p._version = row["version"]
        p._base_version = row["version"]
        return p


class SqlAlchemyBookPackageItemRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add_all(self, items: list[BookPackageItem]) -> None:
        if self._tenant_id is None:
            raise ValueError("add_all() requires a tenant_id")
        now = _now()
        if not items:
            return
        self._session.execute(
            book_package_items_table.insert(),
            [
                {
                    "id": i.id, "school_id": self._tenant_id,
                    "tenant_id": i.tenant_id,
                    "package_version_id": i.package_version_id,
                    "product_entity_id": i.product_entity_id,
                    "product_version_id": i.product_version_id,
                    "created_at": i.created_at or now,
                }
                for i in items
            ],
        )

    def replace_for_package_version(
        self, tenant_id: str, package_version_id: str, items: list[BookPackageItem],
    ) -> None:
        """Only ever invoked for FUTURE (not-yet-effective) versions — the
        composition of an effective version is immutable."""
        self._session.execute(
            book_package_items_table.delete().where(
                book_package_items_table.c.tenant_id == tenant_id,
                book_package_items_table.c.package_version_id == package_version_id,
            )
        )
        self.add_all(items)

    def list_by_package_version(
        self, tenant_id: str, package_version_id: str,
    ) -> list[BookPackageItem]:
        rows = self._session.execute(
            select(book_package_items_table).where(
                book_package_items_table.c.tenant_id == tenant_id,
                book_package_items_table.c.package_version_id == package_version_id,
            ).order_by(book_package_items_table.c.created_at)
        ).mappings().all()
        return [
            BookPackageItem(
                id=r["id"], tenant_id=r["tenant_id"],
                package_version_id=r["package_version_id"],
                product_entity_id=r["product_entity_id"],
                product_version_id=r["product_version_id"],
                created_at=r["created_at"],
            )
            for r in rows
        ]
