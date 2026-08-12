from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
)

# ADR-041 §8 — ratified core-table shape, 1:1 with the live legacy
# ``teachers`` table (created by the initial schema; additive columns
# ``tenant_id`` + ``version`` + ``is_active`` + profile carrier columns
# from migration <bcmp015> ``bcmp015_teacher_modernization`` — additive-
# only, ADR-028 §12). The legacy table carries NO ``school_id`` column —
# the tenant is derived via the ``user_id`` FK -> ``users.school_id``
# (ADR-041 §8/RT-4: the legacy ``users`` row is the IDENTITY/LEGACY
# ANCHOR, retained; the additive ``tenant_id`` is backfilled from the
# join and becomes the tenant-by-construction carrier, ADR-027).
# FKs live in PG (``user_id`` -> users.id; the unique indexes
# ``ix_teachers_employee_code`` / ``ix_teachers_user_id`` pre-exist in
# the live PG schema) — the core table mirrors the shape only
# (BCMP-002…012 precedent). No PG enum exists on the catalog (RT-8 —
# N/A; ``is_active`` boolean only). ``email`` is NOT unique here:
# uniqueness stays Identity's authority (RT-6 — R-02 dual-unique risk
# resolved by the ratification; mirrored NOT NULL + backfilled from
# users.email for the parity carrier).
metadata = MetaData()

teachers_table = Table(
    "teachers",
    metadata,
    Column("id", String(36), primary_key=True),
    # IDENTITY/LEGACY ANCHOR FK (RT-4 — retained verbatim; unique in
    # PG via the pre-existing ``ix_teachers_user_id``).
    Column("user_id", String(36), nullable=False),
    Column("employee_code", String(30), nullable=False),
    # Profile carrier columns (additive — RT-4: Teacher BC owns the
    # business/profile representation; mirrored from the legacy anchor
    # at provisioning, authoritative thereafter).
    Column("first_name", String(100), nullable=False),
    Column("last_name", String(100), nullable=False),
    Column("email", String(255), nullable=False),
    Column("phone", String(20), nullable=True),
    Column("specialization", String(100), nullable=True),
    Column("qualification", String(150), nullable=True),
    Column("hire_date", Date(), nullable=True),
    Column("salary", Numeric(10, 2), nullable=True),
    Column("is_active", Boolean, nullable=False),
    Column("created_at", DateTime(), nullable=False),
    Column("updated_at", DateTime(), nullable=False),
    # ADR-041 §8 — additive modernization columns (migration
    # <bcmp015>; RT-5 same-record reactivation; version = optimistic
    # concurrency, ADR-028 P4). No unique to add — the PG unique
    # indexes pre-exist (E-1; inlined nowhere — sqlite infra tests
    # cover repository behavior, the application layer enforces 409).
    Column("tenant_id", String(36), nullable=False),
    Column("version", Integer, nullable=False),
)
