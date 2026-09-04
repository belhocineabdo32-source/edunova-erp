"""ACT-18 — Admission contact attempts (the BR-105/109 history).

Additive-only (ADR-028). Authorized by **ADR-033 §19.5 (Amendment A1)**,
line item: "CREATE TABLE ``admission_contact_attempts`` … Field set is
**BR-105 and BR-109 exactly**: ``id``, ``tenant_id`` NOT NULL,
``admission_request_id`` FK NOT NULL, ``attempted_at``, ``attempted_by``,
``result``, ``notes``, ``next_follow_up_date`` nullable. Append-only. **No
field beyond BR-105/109 may be invented**".

Exactly one item, exactly eight columns:

``admission_contact_attempts`` — one row per contact attempt, scheduled or
recorded. ``tenant_id`` NOT NULL from this first migration (TI-1).
**Append-only**: no UPDATE and no DELETE path may exist at any layer
(§19.5), which is why the table has no ``version`` column — nothing ever
contends for a row that is only ever inserted, and the §11 leaf precedent
set by ``admission_request_status_history`` applies unchanged.

``result`` is nullable because ``ScheduleContact`` records a contact that has
not happened yet; it fills in when ``RecordContact`` appends the next row.
``next_follow_up_date`` is nullable because a contact may conclude without
another one. Neither is ever corrected in place: §19.5 rules that "the
contact attempt is the source of truth … a changed follow-up date is a new
attempt, because the history is append-only".

``result`` is VARCHAR, not an enum, and that is deliberate: no vocabulary of
result values is ratified anywhere, so inventing one here would be a field
§19.5 does not authorize. The five recommendation labels belong to ACT-20.

Explicitly NOT created here (§19.5 / §19.9, plan ACT-18 field 14):
  * ``admission_requests.next_follow_up_date``      — ACT-19 (the stored
    projection of the latest open attempt; this act stores the date on the
    attempt only, where §19.5 puts the source of truth)
  * ``ix_admission_requests_next_follow_up_date``   — ACT-19
  * ``admission_management_decisions``              — ACT-21
  * no recommendation table at all — ACT-20 is a read model (§19.5)
  * no reminder, task, overdue or escalation column — those terms stay
    forbidden (§19.6) and belong to Operations Center, blocked by GOV-07

No enum work: this act creates one table and touches no PostgreSQL type, so
neither the ``autocommit_block`` nor the "PG has no DROP VALUE" caveat of
``a1b2c3d4e5f7`` applies. The downgrade is therefore complete and reversible.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import context, op

revision = "b2c3d4e5f8a9"
down_revision = "a1b2c3d4e5f7"
branch_labels = None
depends_on = None


def _is_postgresql() -> bool:
    return context.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    """Create the append-only attempt log (ADR-033 §19.5, BR-105/109)."""
    op.create_table(
        "admission_contact_attempts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        # TI-1: tenant_id NOT NULL from the table's first migration.
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column(
            "admission_request_id", sa.String(length=36), nullable=False
        ),
        # BR-105 "Date" — server-generated, so an append-only row cannot be
        # backdated by a client (``changed_at`` precedent, a1b2c3d4e5f7).
        sa.Column(
            "attempted_at", sa.DateTime(timezone=True), nullable=False
        ),
        # BR-105 "User" — ambient ICurrentUser identity (capture-only,
        # empty-safe).
        sa.Column("attempted_by", sa.String(length=100), nullable=True),
        # BR-105 "Result" — free text; nullable while the scheduled contact
        # has not happened. No ratified vocabulary exists, so no enum.
        sa.Column("result", sa.String(length=500), nullable=True),
        # BR-105 "Notes" — the attempt's own free text. NOT an admission
        # note: a contact attempt may not absorb one (§19.9, ACT-18 field 14).
        sa.Column("notes", sa.String(length=2000), nullable=True),
        # BR-105 "Next Follow-up" — authoritative here; the request-level
        # projection column is ACT-19's.
        sa.Column("next_follow_up_date", sa.Date(), nullable=True),
    )

    op.create_index(
        "ix_admission_contact_attempts_tenant_id",
        "admission_contact_attempts",
        ["tenant_id"],
        unique=False,
    )
    op.create_index(
        "ix_admission_contact_attempts_admission_request_id",
        "admission_contact_attempts",
        ["admission_request_id"],
        unique=False,
    )

    # FKs live on PostgreSQL (production schema); SQLite cannot ALTER ADD
    # CONSTRAINT — house precedent a4e8c2f9b1d6.
    if _is_postgresql():
        op.create_foreign_key(
            "fk_admission_contact_attempts_admission_request_id",
            "admission_contact_attempts",
            "admission_requests",
            ["admission_request_id"],
            ["id"],
            ondelete="CASCADE",
        )


def downgrade() -> None:
    """Drop the attempt log — FK, then indexes, then the table."""
    if _is_postgresql():
        op.drop_constraint(
            "fk_admission_contact_attempts_admission_request_id",
            "admission_contact_attempts",
            type_="foreignkey",
        )
    op.drop_index(
        "ix_admission_contact_attempts_admission_request_id",
        table_name="admission_contact_attempts",
    )
    op.drop_index(
        "ix_admission_contact_attempts_tenant_id",
        table_name="admission_contact_attempts",
    )
    op.drop_table("admission_contact_attempts")
