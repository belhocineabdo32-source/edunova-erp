from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ENUM as PgEnum

# ADR-030 §4 — production-anchored core table (live `groups` shape verified in
# BCMP-003 Discovery + additive version/tenant_id from migration 1f2e9a40c5d1).
metadata = MetaData()

# PG enum "groupstatus" — storage vocabulary is the enum NAME tokens
# (PLANNING/OPEN/ACTIVE/PAUSED/COMPLETED/ARCHIVED); the mapper stores
# `GroupStatus.value` directly (zero translation, ADR-030 §4).
# create_type=False: the enum already exists in live PostgreSQL (created by the
# initial schema ff5db1e83255); the declaration aligns the DDD table with the
# existing schema (Board decision 2026-08-14 — critical production bug fix).
group_status_type = PgEnum(
    "PLANNING",
    "OPEN",
    "ACTIVE",
    "PAUSED",
    "COMPLETED",
    "ARCHIVED",
    name="groupstatus",
    create_type=False,
)

group_table = Table(
    "groups",
    metadata,
    Column("id", String(36), primary_key=True),
    # FKs live in PG (migration ff5db1e83255); core table mirrors shapes only
    # (BCMP-002 enrollment_table precedent).
    Column("school_id", String(36), nullable=False),
    Column("subject_id", String(36), nullable=False),
    # D2 optional academic depth (migration d2a1b2c3d4e5): Program/Level are
    # NULL when the real structure does not use them. No placeholder values.
    Column("program_id", String(36), nullable=True),
    Column("level_id", String(36), nullable=True),
    # S4 (F-DP-03) — logical book package assignment (entity_id, no FK:
    # the books table holds one row per version, not one per entity).
    Column("book_package_id", String(36), nullable=True),
    Column("code", String(20), nullable=False),
    # RATIFIED identifier system (migration m8d3e5f7a9b1): canonical
    # Educational Segment (K/T/S/GA) + historical/source-system code.
    Column("segment", String(2), nullable=True),
    Column("legacy_source_code", String(50), nullable=True),
    Column("name", String(100), nullable=False),
    Column("branch", String(100), nullable=True),
    Column("min_capacity", Integer, nullable=False),
    Column("max_capacity", Integer, nullable=False),
    # PG enum "groupstatus" — storage vocabulary is the enum NAME tokens
    # (PLANNING/OPEN/ACTIVE/PAUSED/COMPLETED/ARCHIVED); the mapper stores
    # `GroupStatus.value` directly (zero translation, ADR-030 §4).
    Column("status", group_status_type, nullable=False),
    Column("is_active", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("created_by", String(36), nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("updated_by", String(36), nullable=True),
    # BCMP-003 additive (ADR-030 §7): tenant mirror + ConcurrencyToken.
    Column("tenant_id", String(36), nullable=False),
    Column("version", Integer, nullable=False),
    UniqueConstraint(
        "school_id", "code", name="uq_group_code_per_school"
    ),
)
