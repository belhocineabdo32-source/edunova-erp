"""ACT-17 — Admission pipeline states + permanent state history.

Additive-only (ADR-028). Authorized by **ADR-033 §19.5 (Amendment A1)**,
which fixes the persistence delta at exactly two items — "nothing else":

1. ``admissionstatus`` gains the six labels of §19.3: ``WAITING``,
   ``CONTACT_SCHEDULED``, ``CONTACTED``, ``DEFERRED``, ``CONFIRMED``,
   ``DECLINED``. The three shipped labels (``NEW``, ``ENROLLED``,
   ``CANCELLED``) are untouched, so **existing rows stay valid** — the live
   dataset is one ``CANCELLED`` request.
2. ``admission_request_status_history`` — the permanent transition log:
   ``tenant_id`` NOT NULL from this first migration (TI-1), one row per
   transition, **append-only**. No UPDATE and no DELETE path may exist at
   any layer (§19.5), so this table has no ``version`` column: nothing ever
   contends for a row that is only ever inserted.

The status columns are VARCHAR, not the ``admissionstatus`` enum, and that
is deliberate: a history row records *what happened*, not a live lifecycle
position, so the log must stay readable if the state set ever changes again.

Explicitly NOT created here (§19.5 / §19.9, plan ACT-17 field 14):
  * ``admission_contact_attempts``       — ACT-18
  * ``admission_requests.next_follow_up_date`` — ACT-19
  * ``admission_management_decisions``   — ACT-21
  * no recommendation table at all — ACT-20 is a read model (§19.5)

PostgreSQL enum mechanics (house precedent: ``d3e8b5f1a902`` for
``enrollmentstatus``): PG 12+ forbids ``ALTER TYPE ... ADD VALUE`` inside a
transaction, so the extension runs in an ``autocommit_block``; PG < 16 has
no ``DROP VALUE``, so the downgrade **retains** the six labels (inert, and
unreachable once the code is rolled back) and **must not** recreate the
type. The downgrade therefore drops the index and the table only.

SQLite (the test runner) compiles the enum column to VARCHAR
(``create_type=False``), so the ADD VALUE block is skipped entirely and the
table create is dialect-neutral.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import context, op

revision = "a1b2c3d4e5f7"
down_revision = "f6a7b8c9d0e1"
branch_labels = None
depends_on = None


# The six labels ADR-033 §19.3 adds to the ratified three.
_NEW_STATUS_LABELS = (
    "WAITING",
    "CONTACT_SCHEDULED",
    "CONTACTED",
    "DEFERRED",
    "CONFIRMED",
    "DECLINED",
)


def _is_postgresql() -> bool:
    return context.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    """Apply the additive ACT-17 delta (ADR-033 §19.5)."""
    if _is_postgresql():
        # PG 12+: ADD VALUE cannot be used later in the same transaction —
        # commit the enum extension first (precedent d3e8b5f1a902).
        with op.get_context().autocommit_block():
            for value in _NEW_STATUS_LABELS:
                op.execute(
                    "ALTER TYPE admissionstatus "
                    f"ADD VALUE IF NOT EXISTS '{value}'"
                )

    op.create_table(
        "admission_request_status_history",
        sa.Column("id", sa.String(length=36), primary_key=True),
        # TI-1: tenant_id NOT NULL from the table's first migration.
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column(
            "admission_request_id", sa.String(length=36), nullable=False
        ),
        # Nullable: the first recorded transition of a request created before
        # this act has no observed predecessor state.
        sa.Column("from_status", sa.String(length=30), nullable=True),
        sa.Column("to_status", sa.String(length=30), nullable=False),
        # Ambient ICurrentUser identity (capture-only, empty-safe).
        sa.Column("changed_by", sa.String(length=100), nullable=True),
        sa.Column(
            "changed_at", sa.DateTime(timezone=True), nullable=False
        ),
        # A property of the transition that happened — never of the request.
        sa.Column("reason", sa.String(length=500), nullable=True),
    )

    op.create_index(
        "ix_admission_request_status_history_tenant_id",
        "admission_request_status_history",
        ["tenant_id"],
        unique=False,
    )
    op.create_index(
        "ix_admission_request_status_history_admission_request_id",
        "admission_request_status_history",
        ["admission_request_id"],
        unique=False,
    )

    # FKs live on PostgreSQL (production schema); SQLite cannot ALTER ADD
    # CONSTRAINT — house precedent a4e8c2f9b1d6.
    if _is_postgresql():
        op.create_foreign_key(
            "fk_admission_request_status_history_admission_request_id",
            "admission_request_status_history",
            "admission_requests",
            ["admission_request_id"],
            ["id"],
            ondelete="CASCADE",
        )


def downgrade() -> None:
    """Revert additive changes (enum members retained — PG limitation)."""
    if _is_postgresql():
        op.drop_constraint(
            "fk_admission_request_status_history_admission_request_id",
            "admission_request_status_history",
            type_="foreignkey",
        )
    op.drop_index(
        "ix_admission_request_status_history_admission_request_id",
        table_name="admission_request_status_history",
    )
    op.drop_index(
        "ix_admission_request_status_history_tenant_id",
        table_name="admission_request_status_history",
    )
    op.drop_table("admission_request_status_history")
    # The six admissionstatus labels are intentionally left in place: PG
    # cannot DROP VALUE, and additive members are inert. Recreating the type
    # would be a destructive rewrite (ADR-028) — forbidden.
