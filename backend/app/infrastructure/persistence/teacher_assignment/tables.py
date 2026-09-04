from __future__ import annotations

from sqlalchemy import Column, Date, DateTime, Integer, MetaData, String, Table
from sqlalchemy.dialects.postgresql import ENUM as PgEnum

# RATIFIED Teacher Assignment Core (2026-08-20) — tenant-owned greenfield
# core tables (ADR-027; ``tenant_id`` only, no legacy school_id alias).
# Role/status map to new PG enums (``create_type=False`` — SQLite compiles
# to VARCHAR). Reference columns (teacher/subject/group) are app-layer-
# validated FK anchors (no DB FB-invented constraints), consistent with the
# assessment/admission core-table precedent.
metadata = MetaData()

assignment_role_type = PgEnum(
    "PRIMARY", "CO_TEACHER", "SUBSTITUTE",
    name="assignmentrole",
    create_type=False,
)

capability_status_type = PgEnum(
    "ACTIVE", "INACTIVE",
    name="capabilitystatus",
    create_type=False,
)

teacher_subject_capability_table = Table(
    "teacher_subject_capability",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("teacher_id", String(36), nullable=False),
    Column("subject_id", String(36), nullable=False),
    Column("effective_from", Date, nullable=False),
    Column("effective_to", Date, nullable=True),
    Column("status", capability_status_type, nullable=False),
    Column("verified_by", String(100), nullable=True),
    Column("version", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

group_teacher_assignment_table = Table(
    "group_teacher_assignment",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("group_id", String(36), nullable=False),
    Column("teacher_id", String(36), nullable=False),
    Column("role", assignment_role_type, nullable=False),
    Column("effective_from", Date, nullable=False),
    Column("effective_to", Date, nullable=True),
    Column("notes", String(500), nullable=True),
    Column("version", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)
