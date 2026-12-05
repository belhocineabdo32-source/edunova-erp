"""ADR-044 Phase 2 — Books configuration API schemas (TD §I).

Pydantic request/response models. NOTE: no ISBN field exists anywhere
(ratified Q-B2 exclusion) and no quantity on package items (Q-B4 OPEN).
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class SourceBookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    publisher_ref: str | None = Field(default=None, max_length=200)


class SourceBookUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    publisher_ref: str | None = Field(default=None, max_length=200)
    is_active: bool | None = None


class SourceBookResponse(BaseModel):
    id: str
    school_id: str
    title: str
    publisher_ref: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class BookProductCreate(BaseModel):
    level_id: str
    source_book_id: str
    name: str = Field(min_length=1, max_length=100)
    code: str = Field(min_length=1, max_length=20)
    display_order: int = Field(default=1, ge=1)
    scope_id: str | None = None
    effective_from: date


class BookProductVersionResponse(BaseModel):
    id: str
    entity_id: str
    school_id: str
    level_id: str
    source_book_id: str
    source_title: str | None
    name: str
    code: str
    display_order: int
    scope_id: str | None
    effective_from: date
    status: str
    is_current: bool
    created_at: datetime
    updated_at: datetime


class BookPackageItemCreate(BaseModel):
    product_entity_id: str


class BookPackageCreate(BaseModel):
    level_id: str
    name: str = Field(min_length=1, max_length=100)
    code: str = Field(min_length=1, max_length=20)
    description: str | None = Field(default=None, max_length=255)
    display_order: int = Field(default=1, ge=1)
    # S4 (F-DP-03) — the version price; both omitted = configuration only.
    price_amount: Decimal | None = Field(
        default=None, ge=0, max_digits=12, decimal_places=2
    )
    currency: str | None = Field(default=None, max_length=10)
    effective_from: date
    items: list[BookPackageItemCreate] = Field(default_factory=list)


class BookPackageVersionCreate(BookPackageCreate):
    # TD §I: a successor version carries an explicit full composition —
    # ``items`` is REQUIRED on the version endpoint (may be empty []).
    items: list[BookPackageItemCreate]


class PackageItemResponse(BaseModel):
    product_entity_id: str
    product_version_id: str


class BookPackageVersionResponse(BaseModel):
    id: str
    entity_id: str
    school_id: str
    level_id: str
    name: str
    code: str
    description: str | None
    display_order: int
    price_amount: Decimal | None = None
    currency: str | None = None
    effective_from: date
    status: str
    is_current: bool
    items: list[PackageItemResponse]
    created_at: datetime
    updated_at: datetime

