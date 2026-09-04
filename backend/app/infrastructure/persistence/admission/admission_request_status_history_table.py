from __future__ import annotations

from sqlalchemy import Column, DateTime, MetaData, String, Table

# ADR-033 §19.5 (Amendment A1) — the permanent transition log. Created by
# migration ``a1b2c3d4e5f7`` (ACT-17); FKs live in PG (core tables mirror
# shapes only — BCMP-002..006 precedent).
#
# APPEND-ONLY. OD-1 item 5: history is never silently deleted. There is no
# UPDATE and no DELETE path at any layer — the repository contract declares
# neither, the entity has no mutators, and no route exposes one. A changed
# decision is a NEW transition record, never a rewrite of an old one.
#
# Tenant-by-construction (TI-1): ``tenant_id`` STRING(36) NOT NULL from this
# table's FIRST migration. No ``version`` column — an append-only log is
# never concurrently modified (``admission_notes`` leaf precedent, §11).
#
# ``from_status``/``to_status`` are stored as VARCHAR, not as the
# ``admissionstatus`` PG enum: the log must stay readable after any future
# state-set change, and a history row is a record of what happened rather
# than a live lifecycle position. Additive-only (ADR-028) is preserved
# either way — this is a new table.
metadata = MetaData()

admission_request_status_history_table = Table(
    "admission_request_status_history",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("admission_request_id", String(36), nullable=False),
    # NULL only for a creation record; ACT-17 logs transitions, so it is
    # always populated in practice.
    Column("from_status", String(30), nullable=True),
    Column("to_status", String(30), nullable=False),
    # Ambient ICurrentUser identity (empty-safe — no production actor
    # column; ADR-033 §5.2 capture-only convention).
    Column("changed_by", String(100), nullable=True),
    Column("changed_at", DateTime(timezone=True), nullable=False),
    Column("reason", String(500), nullable=True),
)
