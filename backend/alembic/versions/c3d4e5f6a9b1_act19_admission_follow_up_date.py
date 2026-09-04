"""ACT-19 — Admission follow-up date (the reception queue's indexed column).

Additive-only (ADR-028). Authorized by **ADR-033 §19.5 (Amendment A1)**, two
line items and nothing else:

  * "``admission_requests.next_follow_up_date`` | ADD COLUMN | nullable,
    additive; the **current open** follow-up date, written only by
    ``ScheduleContact`` and ``RecordContact``"
  * "``ix_admission_requests_next_follow_up_date`` | CREATE INDEX | … the
    follow-up index serves the reception queue"

Plan ACT-19 field 9 is explicit — "Additive column, nullable … plus the
follow-up index A1 §19.5 authorizes. **Nothing else**" — so this revision
adds exactly one column and exactly one index.

**The column is a projection, not a second source of truth.** §19.5: "the
contact attempt is the source of truth; ``admission_requests.next_follow_up_
date`` is a stored projection of the latest open attempt … The column is
derived-but-stored, written only by the two commands that own it, and
**never** the place a correction is made — a changed follow-up date is a new
attempt, because the history is append-only." The index is the whole reason
the projection is stored: "call these parents today" over an append-only
history is a per-request aggregate, and pushing that onto the reception
cockpit is the defect ACT-09/ACT-10 exist to remove.

Nullable is mandatory. Every pre-existing row has no open follow-up, and a
request with no follow-up date must be **absent** from the queue rather than
defaulted into it (plan ACT-19 field 12). No server default is set for the
same reason: a default would put every legacy row in someone's call list.

Explicitly NOT created here (§19.6 keeps the vocabulary forbidden; plan
ACT-19 field 14):
  * no ``overdue``, ``escalation``, ``reminder``, ``notification`` or
    ``task`` column, and no state that means any of them — Operations
    Center, blocked by GOV-07
  * no auto-defer and no expiry column — §29 OD-1 records the 90-day
    registration expiration named in PR-7 as having no parameters, so it
    stays NOT_DECIDED
  * ``admission_management_decisions`` — ACT-21
  * no recommendation table — ACT-20 is a read model (§19.5)

No enum work and no table creation, so neither the ``autocommit_block`` nor
the "PostgreSQL has no DROP VALUE" caveat of ``a1b2c3d4e5f7`` applies. The
downgrade drops the index and the column, so it is complete and reversible.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "c3d4e5f6a9b1"
down_revision = "b2c3d4e5f8a9"
branch_labels = None
depends_on = None

_TABLE = "admission_requests"
_COLUMN = "next_follow_up_date"
_INDEX = "ix_admission_requests_next_follow_up_date"


def upgrade() -> None:
    """Add the nullable projection column and the queue index (§19.5)."""
    op.add_column(_TABLE, sa.Column(_COLUMN, sa.Date(), nullable=True))
    # Not a tenant index (``ix_admission_requests_tenant_id`` already exists
    # from the greenfield migration): this one serves the P3-scoped equality
    # the follow-up queue runs, ``tenant_id = ? AND next_follow_up_date = ?``.
    op.create_index(_INDEX, _TABLE, [_COLUMN], unique=False)


def downgrade() -> None:
    """Drop the queue index, then the column."""
    op.drop_index(_INDEX, table_name=_TABLE)
    op.drop_column(_TABLE, _COLUMN)
