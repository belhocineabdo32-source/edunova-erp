from __future__ import annotations

from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table

# ADR-033 §19.5 (Amendment A1) — ``admission_management_decisions``. Created by
# migration ``d4e5f6a7b2c3`` (ACT-21); FKs live in PG (core tables mirror
# shapes only — BCMP-002..006 precedent).
#
# THE FIELD SET IS §19.5 EXACTLY: "id, tenant_id NOT NULL, decision
# (open_group / delay / reject / merge / open_multiple / split), decided_by,
# decided_at, rationale nullable, and the demand context the decision answers.
# **Recording a decision executes nothing**".
#
# ``decision`` is a VARCHAR, **not a new PostgreSQL enum type**. §19.5's DDL
# authorization lists exactly one enum change for the whole amendment —
# extending ``admissionstatus`` — and creating a type is not on it. The
# six-value vocabulary is enforced by the domain enum and the Pydantic body,
# which is where every other admission vocabulary is enforced.
#
# THE DEMAND CONTEXT IS THE DECISION'S OWN INPUTS. §19.8 refuses a
# recommendation table outright ("Demand aggregation (ACT-20) is a read model
# over existing rows"), so there is no ``recommendation_id`` here and never
# will be — ACT-21 field 13 requires recording "the decision's own inputs, not
# a foreign key into a table that will never exist". Those inputs are
# ``program_id``, ``level_id`` and ``pending_demand_count``: a frozen snapshot
# of what was true when the human decided. A count is not a recommendation —
# no threshold, no label, no advice — so nothing here does ACT-20's work.
#
# APPEND-ONLY. ACT-21 field 12 requires the record be durable, attributed and
# preserved, and OD-1 item 5 forbids silent deletion, so there is no UPDATE
# and no DELETE path at any layer — the repository contract declares neither,
# the entity has no mutators, and no route exposes one. A changed mind is a NEW
# decision row.
#
# Tenant-by-construction (TI-1): ``tenant_id`` STRING(36) NOT NULL from this
# table's FIRST migration. No ``version`` column — an append-only log is never
# concurrently modified (``admission_notes`` leaf precedent, §11).
#
# NOT A STATUS. §19.3 rules that the management decision produces no lifecycle
# state; a row here never moves ``admission_requests.status``, appends no
# status history and bumps no ``version``.
metadata = MetaData()

admission_management_decisions_table = Table(
    "admission_management_decisions",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    # The request the decision was taken against — the anchor that makes
    # ACT-21 field 8's "decision history on the request" a query rather than a
    # scan. NOT NULL: a decision that answers for nothing is not a record.
    Column("admission_request_id", String(36), nullable=False),
    # §19.5 ``decision`` — one of the authorized six, stored as its lowercase
    # value. Width 32 covers the longest (``open_multiple``, 13) with room for
    # no growth beyond an amendment.
    Column("decision", String(32), nullable=False),
    # §19.5 ``decided_by`` — the ambient ICurrentUser identity (empty-safe; no
    # production actor column, ADR-033 §5.2 capture-only convention).
    Column("decided_by", String(100), nullable=True),
    # §19.5 ``decided_at`` — NOT NULL: an unattributed-in-time decision cannot
    # be explained later, and field 12 requires the timestamp.
    Column("decided_at", DateTime(timezone=True), nullable=False),
    # §19.5 ``rationale`` **nullable** — stated as nullable there, so a
    # decision is valid without one. Bound 500 mirrors the ratified
    # ``admission_request_status_history.reason``.
    Column("rationale", String(500), nullable=True),
    # The demand context (§19.5), recorded as inputs. Program and level are the
    # demand group; the count is the pre-decision pool size at that moment.
    Column("program_id", String(36), nullable=False),
    Column("level_id", String(36), nullable=False),
    Column("pending_demand_count", Integer, nullable=False),
)
