"""ACT-21 — Admission management decisions (the durable decision record).

Additive-only (ADR-028). Authorized by **ADR-033 §19.5 (Amendment A1)**, line
item: "CREATE TABLE ``admission_management_decisions`` … ``id``, ``tenant_id``
NOT NULL, ``decision`` (open_group / delay / reject / merge / open_multiple /
split), ``decided_by``, ``decided_at``, ``rationale`` nullable, and the demand
context the decision answers. **Recording a decision executes nothing**".

Exactly one item, exactly ten columns:

``admission_management_decisions`` — one row per management decision taken
against a request. ``tenant_id`` NOT NULL from this first migration (TI-1).
**Append-only**: no UPDATE and no DELETE path may exist at any layer, which is
why the table has no ``version`` column — nothing ever contends for a row that
is only ever inserted, and the §11 leaf precedent set by
``admission_request_status_history`` applies unchanged. A changed mind is a new
decision row, never a rewrite of an old one.

``decision`` is VARCHAR, **not a new PostgreSQL enum type**. §19.5's DDL
authorization lists exactly one enum change for the whole amendment —
extending ``admissionstatus`` (done by ``a1b2c3d4e5f7``) — and creating a type
is not on it. The six-value vocabulary is enforced by the domain enum and the
Pydantic body, which is where every other admission vocabulary is enforced.

``program_id``, ``level_id`` and ``pending_demand_count`` are "the demand
context the decision answers", recorded as the **decision's own inputs**.
§19.8 refuses a recommendation table outright — "Demand aggregation (ACT-20) is
a read model over existing rows" — so there is deliberately no
``recommendation_id`` column and no FK into a table that will never exist
(plan ACT-21 field 13). The count is a frozen snapshot: a count is not a
recommendation, carrying no threshold, no label and no advice.

``rationale`` is nullable because §19.5 says nullable — a decision is valid
without a written justification, and requiring one would invent a rule the
owner has not ratified.

Explicitly NOT created here (§19.5 / §19.9, plan ACT-21 fields 13/14):
  * no recommendation table at all — ACT-20 is a read model (§19.5/§19.8), and
    it stays blocked on the owner's demand threshold
  * no ``group_id``, no enrollment column, no link to anything this decision
    might have executed — recording a decision executes nothing, so there is
    nothing to point at
  * no approval, queue, task, reminder, overdue or escalation column — those
    terms stay forbidden (§19.6); an approval queue is GOV-07
  * no change to ``admission_requests``: the management decision produces no
    lifecycle state (§19.3), so no status column, no new status value and no
    projection column is touched
  * no permission-catalogue row — ``admission.decide`` is seeded in the
    identity seeds, not in a table (there is no catalogue table)

No enum work: this act creates one table and touches no PostgreSQL type, so
neither the ``autocommit_block`` nor the "PG has no DROP VALUE" caveat of
``a1b2c3d4e5f7`` applies. The downgrade is therefore complete and reversible.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import context, op

revision = "d4e5f6a7b2c3"
down_revision = "c3d4e5f6a9b1"
branch_labels = None
depends_on = None


def _is_postgresql() -> bool:
    return context.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    """Create the append-only management-decision record (ADR-033 §19.5)."""
    op.create_table(
        "admission_management_decisions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        # TI-1: tenant_id NOT NULL from the table's first migration.
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        # The request the decision was taken against — the anchor that makes
        # "decision history on the request" a query rather than a scan.
        sa.Column(
            "admission_request_id", sa.String(length=36), nullable=False
        ),
        # §19.5 ``decision`` — one of the authorized six, lowercase. VARCHAR,
        # not a type: §19.5 authorizes no new enum.
        sa.Column("decision", sa.String(length=32), nullable=False),
        # §19.5 ``decided_by`` — ambient ICurrentUser identity (capture-only,
        # empty-safe).
        sa.Column("decided_by", sa.String(length=100), nullable=True),
        # §19.5 ``decided_at`` — server-generated, so an append-only row cannot
        # be backdated by a client (``changed_at`` precedent, a1b2c3d4e5f7).
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=False),
        # §19.5 ``rationale`` **nullable** — bound mirrors the ratified
        # ``admission_request_status_history.reason``.
        sa.Column("rationale", sa.String(length=500), nullable=True),
        # §19.5 "the demand context the decision answers", as inputs.
        sa.Column("program_id", sa.String(length=36), nullable=False),
        sa.Column("level_id", sa.String(length=36), nullable=False),
        sa.Column("pending_demand_count", sa.Integer(), nullable=False),
    )

    op.create_index(
        "ix_admission_management_decisions_tenant_id",
        "admission_management_decisions",
        ["tenant_id"],
        unique=False,
    )
    op.create_index(
        "ix_admission_management_decisions_admission_request_id",
        "admission_management_decisions",
        ["admission_request_id"],
        unique=False,
    )

    # FKs live on PostgreSQL (production schema); SQLite cannot ALTER ADD
    # CONSTRAINT — house precedent a4e8c2f9b1d6. The FK is to the request only:
    # there is no second FK, because there is no recommendation table (§19.8).
    if _is_postgresql():
        op.create_foreign_key(
            "fk_admission_management_decisions_admission_request_id",
            "admission_management_decisions",
            "admission_requests",
            ["admission_request_id"],
            ["id"],
            ondelete="CASCADE",
        )


def downgrade() -> None:
    """Drop the decision record — FK, then indexes, then the table."""
    if _is_postgresql():
        op.drop_constraint(
            "fk_admission_management_decisions_admission_request_id",
            "admission_management_decisions",
            type_="foreignkey",
        )
    op.drop_index(
        "ix_admission_management_decisions_admission_request_id",
        table_name="admission_management_decisions",
    )
    op.drop_index(
        "ix_admission_management_decisions_tenant_id",
        table_name="admission_management_decisions",
    )
    op.drop_table("admission_management_decisions")
