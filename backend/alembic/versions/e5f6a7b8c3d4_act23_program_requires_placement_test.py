"""ACT-23 — ``programs.requires_placement_test`` (the one released column).

Additive-only (ADR-028). Authorized by **ADR-033 §20.6 (Amendment A2)**, item
1 of four, quoted in full:

    "**1. ``programs.requires_placement_test``** — ``BOOLEAN NOT NULL DEFAULT
    false``. Additive; every existing program keeps today's behaviour, which is
    the ACT-23 risk that matters (defaulting to true would gate every program
    and halt admissions). Not on ``curricula``, ``levels`` or ``scopes``."

Exactly one column, on exactly one table. §20.8 states the release precisely —
"**ADR-031 §9 — exactly one column released.** … ``requires_placement_test`` is
released; ``PlacementPolicy`` remains forbidden … No other Program column,
table, command or event is released, and §9 is otherwise intact" — and narrows
ADR-044 identically, so the ADR-044 Phase 1 tables (``curricula``, ``levels``,
``scopes``) gain nothing here: "ADR-044's configuration surface does not acquire
a placement dimension".

**The server default is the whole safety property.** The column is NOT NULL on
a populated table (42 active levels across five programs), so a default is
required for the ALTER to succeed at all — but ``false`` specifically, not
``true``, is what plan ACT-23 field 15 identifies as the risk that matters:
"Defaulting to true would gate every existing program and halt admissions."
The default is kept after the back-fill rather than dropped, because §20.6
specifies the column as ``NOT NULL DEFAULT false`` — a program that says
nothing requires nothing.

**The flag declares whether, never how.** That is §20.2's distinction and the
reason this revision creates no companion object: no ``PlacementPolicy`` table
(§20.8 keeps the name forbidden), no scoring band, threshold, grade or mapping
table (§20.6/§20.10 leave all of it undecided), and no fee, price or amount
column (the 500 DA placement fee is CR-A6, blocked by GOV-09). Deciding *how*
is Admission's, and its three tables are ACT-24's, not this revision's.

Explicitly NOT created here (§20.6 / §20.8 / plan ACT-23 field 14):
  * no ``admission_placement_tests`` / ``admission_placement_results`` /
    ``admission_placement_level_overrides`` — ACT-24 owns all three
  * no ``placementteststatus`` PG enum — also ACT-24's, and this revision
    touches no PostgreSQL type at all
  * no per-level or per-curriculum flag — §20.10 item 7 leaves per-level
    variation undecided and assigns it to a future ADR-031/ADR-044 act
  * no gate: the flag is inert on arrival. §20.7 puts the gate on Admission's
    own ``Confirm`` command, which is ACT-25
  * nothing on ``admission_requests`` — the flag lives on Program, and the
    value actually used at scheduling time is recorded by ACT-24 on its own
    row (``requires_flag_at_scheduling``), never re-derived from here

No enum work and no table creation, so neither the ``autocommit_block`` nor the
"PostgreSQL has no DROP VALUE" caveat of ``a1b2c3d4e5f7`` applies. The
downgrade drops the column, so it is complete and reversible.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "e5f6a7b8c3d4"
down_revision = "d4e5f6a7b2c3"
branch_labels = None
depends_on = None

_TABLE = "programs"
_COLUMN = "requires_placement_test"


def upgrade() -> None:
    """Add the single released Program column (ADR-033 §20.6 item 1)."""
    op.add_column(
        _TABLE,
        sa.Column(
            _COLUMN,
            sa.Boolean(),
            nullable=False,
            # NOT NULL on a populated table needs a default; ``false`` is the
            # one §20.6 specifies, and it is retained rather than dropped.
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    """Drop the column. Nothing else was created, so nothing else is undone."""
    op.drop_column(_TABLE, _COLUMN)
