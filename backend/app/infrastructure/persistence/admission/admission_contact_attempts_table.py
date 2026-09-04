from __future__ import annotations

from sqlalchemy import Column, Date, DateTime, MetaData, String, Table

# ADR-033 §19.5 (Amendment A1) — ``admission_contact_attempts``, the
# withdrawn §11 refusal. Created by migration ``b2c3d4e5f8a9`` (ACT-18);
# FKs live in PG (core tables mirror shapes only — BCMP-002..006 precedent).
#
# THE FIELD SET IS BR-105 AND BR-109 EXACTLY: id, tenant_id,
# admission_request_id, attempted_at, attempted_by, result, notes,
# next_follow_up_date. §19.5 states that **no field beyond BR-105/109 may be
# invented**, so this table has eight columns and gains a ninth only by
# amendment.
#
# APPEND-ONLY. BR-105 records every attempt and OD-1 item 5 forbids silent
# deletion, so there is no UPDATE and no DELETE path at any layer — the
# repository contract declares neither, the entity has no mutators, and no
# route exposes one. A changed follow-up date is a NEW attempt (§19.5).
#
# Tenant-by-construction (TI-1): ``tenant_id`` STRING(36) NOT NULL from this
# table's FIRST migration. No ``version`` column — an append-only log is
# never concurrently modified (``admission_notes`` leaf precedent, §11).
#
# ``next_follow_up_date`` is a DATE, and it is the **source of truth**:
# §19.5 makes ``admission_requests.next_follow_up_date`` a stored projection
# of the latest open attempt. That projection column and the reception-queue
# index over it are ACT-19, not this act.
metadata = MetaData()

admission_contact_attempts_table = Table(
    "admission_contact_attempts",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("admission_request_id", String(36), nullable=False),
    # BR-105 "Date" — when the attempt was recorded. NOT NULL: an attempt
    # with no date is not a recorded attempt.
    Column("attempted_at", DateTime(timezone=True), nullable=False),
    # BR-105 "User" — the ambient ICurrentUser identity (empty-safe; no
    # production actor column, ADR-033 §5.2 capture-only convention).
    Column("attempted_by", String(100), nullable=True),
    # BR-105 "Result" — free text. NULLABLE because §19.4 authorizes
    # ``ScheduleContact`` to record an attempt that has not happened yet;
    # ``RecordContact`` requires it at the command and schema boundary.
    Column("result", String(500), nullable=True),
    # BR-105 "Notes" — the note OF THIS ATTEMPT. Not an ``admission_notes``
    # row: an attempt is not a note and neither absorbs the other (§19.9).
    Column("notes", String(2000), nullable=True),
    # BR-105 "Next Follow-up" — the open follow-up date this attempt leaves.
    Column("next_follow_up_date", Date, nullable=True),
)
