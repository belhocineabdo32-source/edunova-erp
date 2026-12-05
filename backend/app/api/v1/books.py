"""Books Configuration API — ADR-044 Phase 2 (ratified TD §I).

Surface (TD contracts):
  Source books
    GET  /book-source-books?include_inactive=
    POST /book-source-books
    PUT  /book-source-books/{id}                    (title/publisher/is_active)
  Book products (versioned)
    GET  /book-products?level_id=&at=<ISO date>     current (or as-of) resolution
    GET  /book-products/{entity_id}/versions        full version timeline
    POST /book-products                             first version
    POST /book-products/{entity_id}/versions        prepare successor version
    POST /book-products/{version_id}/retire         explicit retirement
  Book packages (versioned + composition)
    GET  /book-packages?level_id=&at=
    GET  /book-packages/{entity_id}/versions
    POST /book-packages                             first version (+composition)
    POST /book-packages/{entity_id}/versions        prepare successor version
    POST /book-packages/{version_id}/retire

RBAC: the ratified Q-B8 family — ``books.view`` (read) and ``books.manage``
(all Books Configuration operations: creation, modification, lifecycle
retirement/deactivation, Level→Product/Level→Package wiring). There is
deliberately NO delete endpoint and NO books.delete code: retirement/
deactivation is the lifecycle operation, and no finer-grained write codes
exist beyond books.manage (Implementation Authorization Act — do not invent
more).

Boundaries: tenant-scoped everywhere (cross-tenant ids → 403 probe / 404);
no pricing, no sales, no inventory, no Finance surface (unchanged); no ISBN.
"""
from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.program.books_handlers import (
    CreateBookPackageCommand,
    CreateBookPackageHandler,
    CreateBookProductCommand,
    CreateBookProductHandler,
    CreateSourceBookCommand,
    CreateSourceBookHandler,
    PrepareBookPackageVersionCommand,
    PrepareBookPackageVersionHandler,
    PrepareBookProductVersionCommand,
    PrepareBookProductVersionHandler,
    RetireBookPackageVersionCommand,
    RetireBookPackageVersionHandler,
    RetireBookProductVersionCommand,
    RetireBookProductVersionHandler,
    UpdateSourceBookCommand,
    UpdateSourceBookHandler,
)
from app.db.session import get_db
from app.domains.program.entities.books import BookPackage, BookProduct
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.program.book_repositories import (
    SqlAlchemyBookPackageItemRepository,
    SqlAlchemyBookPackageRepository,
    SqlAlchemyBookProductRepository,
    SqlAlchemyBookSourceBookRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.schemas.book import (
    BookPackageCreate,
    BookPackageVersionCreate,
    BookPackageVersionResponse,
    BookProductCreate,
    BookProductVersionResponse,
    PackageItemResponse,
    SourceBookCreate,
    SourceBookResponse,
    SourceBookUpdate,
)

router = APIRouter(tags=["Books"])


def _today() -> date:
    return datetime.now().date()


def _fail(result) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    message = (error.message if error is not None else "Operation failed") or "Operation failed"
    if code == "NOT_FOUND":
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=message)
    if code == "CONFLICT":
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=message)
    if code == "VALIDATION":
        # TD §I: validation failures (level/scope/source mismatch, same-Level
        # item violation, backdated effective_from) → 422, not 400.
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=message
        )
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=message)


def _run(handler, command):
    try:
        result = handler.handle(command)
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _probe(session: Session, repository, row_id: str, tenant_id: str, kind: str) -> None:
    """Anti-enumeration probe for VERSION-id lookups: same-tenant miss → 404;
    other-tenant hit → 403."""
    if repository.get_by_id(row_id) is not None:
        return
    unscoped = type(repository)(session)
    if unscoped.get_by_id(row_id) is not None:
        raise ForbiddenHTTP(f"You do not have access to this {kind}")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail=f"{kind} not found"
    )


def _probe_entity(session: Session, repository, entity_id: str, tenant_id: str,
                  kind: str) -> None:
    """Anti-enumeration probe for LOGICAL-entity lookups (versioned
    aggregates): the entity exists if any version row exists. Same-tenant
    miss → 404; other-tenant hit → 403."""
    if repository.list_versions(tenant_id, entity_id):
        return
    unscoped = type(repository)(session)
    if unscoped.list_versions(tenant_id, entity_id):
        raise ForbiddenHTTP(f"You do not have access to this {kind}")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail=f"{kind} not found"
    )


# ---------------------------------------------------------------------------
# Source books
# ---------------------------------------------------------------------------

def _source_book_response(book) -> SourceBookResponse:
    return SourceBookResponse(
        id=str(book.id), school_id=book.tenant_id, title=book.title,
        publisher_ref=book.publisher_ref, is_active=book.is_active,
        created_at=book.created_at or datetime.now(),
        updated_at=book.updated_at or datetime.now(),
    )


@router.get("/book-source-books", response_model=list[SourceBookResponse])
def list_source_books(
    include_inactive: bool = Query(default=False),
    current_user=Depends(require_permission("books.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    books = SqlAlchemyBookSourceBookRepository(db, tenant_id=tenant_id).list_by_tenant(
        tenant_id, include_inactive=include_inactive,
    )
    return [_source_book_response(b) for b in books]


@router.post(
    "/book-source-books", response_model=SourceBookResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_source_book(
    data: SourceBookCreate,
    current_user=Depends(require_permission("books.manage")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    book = _run(
        CreateSourceBookHandler(
            SqlAlchemyBookSourceBookRepository(db, tenant_id=tenant_id),
            SessionUnitOfWork(db),
        ),
        CreateSourceBookCommand(
            tenant_id=tenant_id, title=data.title,
            publisher_ref=data.publisher_ref,
        ),
    )
    return _source_book_response(book)


@router.put("/book-source-books/{source_book_id}", response_model=SourceBookResponse)
def update_source_book(
    source_book_id: str,
    data: SourceBookUpdate,
    current_user=Depends(require_permission("books.manage")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = SqlAlchemyBookSourceBookRepository(db, tenant_id=tenant_id)
    _probe(db, repo, source_book_id, tenant_id, "source book")
    book = _run(
        UpdateSourceBookHandler(repo, SessionUnitOfWork(db)),
        UpdateSourceBookCommand(
            tenant_id=tenant_id, source_book_id=source_book_id,
            title=data.title, publisher_ref=data.publisher_ref,
            is_active=data.is_active,
        ),
    )
    return _source_book_response(book)


def _lifecycle_source_book(
    source_book_id: str, is_active: bool, db: Session, tenant_id: str,
) -> SourceBookResponse:
    repo = SqlAlchemyBookSourceBookRepository(db, tenant_id=tenant_id)
    _probe(db, repo, source_book_id, tenant_id, "source book")
    book = _run(
        UpdateSourceBookHandler(repo, SessionUnitOfWork(db)),
        UpdateSourceBookCommand(
            tenant_id=tenant_id, source_book_id=source_book_id,
            is_active=is_active,
        ),
    )
    return _source_book_response(book)


@router.post("/book-source-books/{source_book_id}/activate", response_model=SourceBookResponse)
def activate_source_book(
    source_book_id: str,
    current_user=Depends(require_permission("books.manage")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """TD §I — explicit deactivate/activate lifecycle (soft retirement)."""
    return _lifecycle_source_book(source_book_id, True, db, tenant_id)


@router.post("/book-source-books/{source_book_id}/deactivate", response_model=SourceBookResponse)
def deactivate_source_book(
    source_book_id: str,
    current_user=Depends(require_permission("books.manage")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """TD §I — explicit deactivate/activate lifecycle (soft retirement)."""
    return _lifecycle_source_book(source_book_id, False, db, tenant_id)


# ---------------------------------------------------------------------------
# Book products (versioned)
# ---------------------------------------------------------------------------

def _source_titles(db: Session, tenant_id: str) -> dict[str, str]:
    """TD §I — product responses carry ``source_title`` (identity fact from
    the Source Book; never duplicated into product rows)."""
    repo = SqlAlchemyBookSourceBookRepository(db, tenant_id=tenant_id)
    return {
        str(b.id): b.title
        for b in repo.list_by_tenant(tenant_id, include_inactive=True)
    }


def _product_response(
    product: BookProduct, current, sources: dict[str, str],
) -> BookProductVersionResponse:
    return BookProductVersionResponse(
        id=str(product.id), entity_id=product.entity_id,
        school_id=product.tenant_id, level_id=product.level_id,
        source_book_id=product.source_book_id,
        source_title=sources.get(product.source_book_id),
        name=product.name, code=product.code.value,
        display_order=product.display_order, scope_id=product.scope_id,
        effective_from=product.effective_from, status=product.status,
        is_current=(
            current is not None and str(current.id) == str(product.id)
        ),
        created_at=product.created_at or datetime.now(),
        updated_at=product.updated_at or datetime.now(),
    )


@router.get("/book-products", response_model=list[BookProductVersionResponse])
def list_book_products(
    level_id: str | None = Query(default=None),
    scope_id: str | None = Query(default=None),
    at: date | None = Query(default=None, description="as-of date (default: today)"),
    current_user=Depends(require_permission("books.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = SqlAlchemyBookProductRepository(db, tenant_id=tenant_id)
    as_of = at or _today()
    products = repo.list_current(tenant_id, level_id, as_of, scope_id=scope_id)
    sources = _source_titles(db, tenant_id)
    return [_product_response(p, p, sources) for p in products]


@router.get(
    "/book-products/{entity_id}/versions",
    response_model=list[BookProductVersionResponse],
)
def list_book_product_versions(
    entity_id: str,
    current_user=Depends(require_permission("books.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = SqlAlchemyBookProductRepository(db, tenant_id=tenant_id)
    versions = repo.list_versions(tenant_id, entity_id)
    if not versions:
        _probe_entity(db, repo, entity_id, tenant_id, "book product")
    current = repo.get_current(tenant_id, entity_id, _today())
    sources = _source_titles(db, tenant_id)
    return [_product_response(v, current, sources) for v in versions]


@router.post(
    "/book-products", response_model=BookProductVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_book_product(
    data: BookProductCreate,
    current_user=Depends(require_permission("books.manage")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    product = _run(
        CreateBookProductHandler(
            SqlAlchemyBookProductRepository(db, tenant_id=tenant_id),
            SqlAlchemyBookSourceBookRepository(db, tenant_id=tenant_id),
            SessionUnitOfWork(db),
            db,
        ),
        CreateBookProductCommand(
            tenant_id=tenant_id, level_id=data.level_id,
            source_book_id=data.source_book_id, name=data.name,
            code=data.code, display_order=data.display_order,
            scope_id=data.scope_id, effective_from=data.effective_from,
        ),
    )
    sources = _source_titles(db, tenant_id)
    return _product_response(product, None, sources)


@router.post(
    "/book-products/{entity_id}/versions",
    response_model=BookProductVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
def prepare_book_product_version(
    entity_id: str,
    data: BookProductCreate,
    current_user=Depends(require_permission("books.manage")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = SqlAlchemyBookProductRepository(db, tenant_id=tenant_id)
    _probe_entity(db, repo, entity_id, tenant_id, "book product")
    product = _run(
        PrepareBookProductVersionHandler(
            repo,
            SqlAlchemyBookSourceBookRepository(db, tenant_id=tenant_id),
            SessionUnitOfWork(db),
            db,
        ),
        PrepareBookProductVersionCommand(
            tenant_id=tenant_id, entity_id=entity_id,
            level_id=data.level_id, source_book_id=data.source_book_id,
            name=data.name, code=data.code,
            display_order=data.display_order, scope_id=data.scope_id,
            effective_from=data.effective_from,
        ),
    )
    current = repo.get_current(tenant_id, entity_id, _today())
    sources = _source_titles(db, tenant_id)
    return _product_response(product, current, sources)


@router.post("/book-products/{version_id}/retire", response_model=BookProductVersionResponse)
def retire_book_product_version(
    version_id: str,
    current_user=Depends(require_permission("books.manage")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = SqlAlchemyBookProductRepository(db, tenant_id=tenant_id)
    _probe(db, repo, version_id, tenant_id, "book product version")
    product = _run(
        RetireBookProductVersionHandler(repo, SessionUnitOfWork(db)),
        RetireBookProductVersionCommand(
            tenant_id=tenant_id, version_id=version_id,
        ),
    )
    current = repo.get_current(tenant_id, product.entity_id, _today())
    sources = _source_titles(db, tenant_id)
    return _product_response(product, current, sources)


# ---------------------------------------------------------------------------
# Book packages (versioned + composition)
# ---------------------------------------------------------------------------

def _package_response(
    package: BookPackage, items, current,
) -> BookPackageVersionResponse:
    return BookPackageVersionResponse(
        id=str(package.id), entity_id=package.entity_id,
        school_id=package.tenant_id, level_id=package.level_id,
        name=package.name, code=package.code.value,
        description=package.description,
        display_order=package.display_order,
        price_amount=package.price_amount,
        currency=package.currency,
        effective_from=package.effective_from, status=package.status,
        is_current=(
            current is not None and str(current.id) == str(package.id)
        ),
        items=[
            PackageItemResponse(
                product_entity_id=i.product_entity_id,
                product_version_id=i.product_version_id,
            )
            for i in items
        ],
        created_at=package.created_at or datetime.now(),
        updated_at=package.updated_at or datetime.now(),
    )


@router.get("/book-packages", response_model=list[BookPackageVersionResponse])
def list_book_packages(
    level_id: str | None = Query(default=None),
    at: date | None = Query(default=None, description="as-of date (default: today)"),
    current_user=Depends(require_permission("books.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    packages_repo = SqlAlchemyBookPackageRepository(db, tenant_id=tenant_id)
    items_repo = SqlAlchemyBookPackageItemRepository(db, tenant_id=tenant_id)
    as_of = at or _today()
    result = []
    for package in packages_repo.list_current(tenant_id, level_id, as_of):
        items = items_repo.list_by_package_version(tenant_id, str(package.id))
        result.append(_package_response(package, items, package))
    return result


@router.get(
    "/book-packages/{entity_id}/versions",
    response_model=list[BookPackageVersionResponse],
)
def list_book_package_versions(
    entity_id: str,
    current_user=Depends(require_permission("books.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    packages_repo = SqlAlchemyBookPackageRepository(db, tenant_id=tenant_id)
    items_repo = SqlAlchemyBookPackageItemRepository(db, tenant_id=tenant_id)
    versions = packages_repo.list_versions(tenant_id, entity_id)
    if not versions:
        _probe_entity(db, packages_repo, entity_id, tenant_id, "book package")
    current = packages_repo.get_current(tenant_id, entity_id, _today())
    return [
        _package_response(
            v, items_repo.list_by_package_version(tenant_id, str(v.id)), current,
        )
        for v in versions
    ]


@router.post(
    "/book-packages", response_model=BookPackageVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_book_package(
    data: BookPackageCreate,
    current_user=Depends(require_permission("books.manage")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    package, items = _run(
        CreateBookPackageHandler(
            SqlAlchemyBookPackageRepository(db, tenant_id=tenant_id),
            SqlAlchemyBookPackageItemRepository(db, tenant_id=tenant_id),
            SqlAlchemyBookProductRepository(db, tenant_id=tenant_id),
            SessionUnitOfWork(db),
            db,
        ),
        CreateBookPackageCommand(
            tenant_id=tenant_id, level_id=data.level_id, name=data.name,
            code=data.code, description=data.description,
            display_order=data.display_order,
            price_amount=data.price_amount,
            currency=data.currency,
            effective_from=data.effective_from,
            product_entity_ids=[i.product_entity_id for i in data.items],
        ),
    )
    return _package_response(package, items, None)


@router.post(
    "/book-packages/{entity_id}/versions",
    response_model=BookPackageVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
def prepare_book_package_version(
    entity_id: str,
    data: BookPackageVersionCreate,
    current_user=Depends(require_permission("books.manage")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    packages_repo = SqlAlchemyBookPackageRepository(db, tenant_id=tenant_id)
    _probe_entity(db, packages_repo, entity_id, tenant_id, "book package")
    package, items = _run(
        PrepareBookPackageVersionHandler(
            packages_repo,
            SqlAlchemyBookPackageItemRepository(db, tenant_id=tenant_id),
            SqlAlchemyBookProductRepository(db, tenant_id=tenant_id),
            SessionUnitOfWork(db),
            db,
        ),
        PrepareBookPackageVersionCommand(
            tenant_id=tenant_id, entity_id=entity_id,
            level_id=data.level_id, name=data.name, code=data.code,
            description=data.description,
            display_order=data.display_order,
            price_amount=data.price_amount,
            currency=data.currency,
            effective_from=data.effective_from,
            product_entity_ids=[i.product_entity_id for i in data.items],
        ),
    )
    current = packages_repo.get_current(tenant_id, entity_id, _today())
    return _package_response(package, items, current)


@router.post("/book-packages/{version_id}/retire", response_model=BookPackageVersionResponse)
def retire_book_package_version(
    version_id: str,
    current_user=Depends(require_permission("books.manage")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    packages_repo = SqlAlchemyBookPackageRepository(db, tenant_id=tenant_id)
    items_repo = SqlAlchemyBookPackageItemRepository(db, tenant_id=tenant_id)
    _probe(db, packages_repo, version_id, tenant_id, "book package version")
    package = _run(
        RetireBookPackageVersionHandler(packages_repo, SessionUnitOfWork(db)),
        RetireBookPackageVersionCommand(
            tenant_id=tenant_id, version_id=version_id,
        ),
    )
    current = packages_repo.get_current(tenant_id, package.entity_id, _today())
    items = items_repo.list_by_package_version(tenant_id, str(package.id))
    return _package_response(package, items, current)
