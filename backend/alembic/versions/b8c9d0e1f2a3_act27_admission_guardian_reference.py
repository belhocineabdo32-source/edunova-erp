"""ACT-27 — Guardian context on the Admission record.

Additive-only (ADR-028). Authorized by **ADR-037 §18.6 (Amendment A1)**, whose
own words are the boundary of this revision:

    "A nullable ``admission_requests.guardian_id`` FK → ``guardians.id`` is a
    **reference, not ownership and not a copy** — exactly the shape R-7 of this
    ADR ratifies for ``enrollments.student_id``, read in the opposite
    direction."

ACT-26's ``a7b8c9d0e1f2`` deliberately left this column out — its own header
says so — because §18.5 scopes that revision to "two tables, one enum, and the
single identity-only reference column of §18.6", and the reference column is
this act's change. It ships here, and the FK now has a target.

**One column, nullable, identity-only.** Nullable is not a convenience: every
historical request predates ``guardians`` entirely, and ACT-27 field 15 names
making the reference NOT NULL as the failure that would move ownership into
Admission and contradict ADR-033 R-4 — which GOV-02 deliberately left standing
verbatim. Identity-only means exactly what ``student_id``, ``program_id`` and
``level_id`` already mean on this table: a stored id, never a navigation path,
never a snapshot.

**Nothing is backfilled, and nothing is synchronised.**
``admission_requests.guardian_name`` and ``admission_requests.guardian_phone``
are retained exactly as they are — not altered, not dropped, not deprecated,
not renamed. §18.6 records the reason in terms: they are the R-4 seed capture
of what an applicant said at the desk, they are historical rows nothing may
rewrite, and converting them into links would require the deduplication rule
§18.10 item 1 withholds. ACT-27 field 15's failure mode — "dropping the
free-text columns destroys history" — is closed by leaving them alone.
Deriving ``guardian_id`` from them would be the §18.10 item 8 backfill, and it
is not performed here or anywhere: every existing row upgrades to NULL.

**No ``ondelete`` on the FK**, for the reason ACT-26 gives for its own three:
§18.10 item 2 leaves guardian deletion undecided — "No ``DELETE`` on
``guardians``, no cascade from ``students``, no orphan cleanup" — so a CASCADE
or SET NULL here would be unreachable machinery encoding a deletion policy no
source ratifies. The FK lives on PostgreSQL only; SQLite cannot ALTER ADD
CONSTRAINT (house precedent ``a4e8c2f9b1d6``, and ``a7b8c9d0e1f2`` immediately
before it).

**No index.** §18.5 pins ACT-26's index set at three and says "nothing else";
ACT-27 field 9 authorizes "an additive nullable reference column" and no more.
The three reference columns already on this table — ``student_id``,
``subject_id``, ``enrollment_id`` — carry no index either, so this matches both
the ruling and the table's own precedent.

Explicitly NOT created (§18.6 / §18.10 / plan ACT-27 field 14):
  * **no column on ``students``** — no ``parent_id``, no ``guardian_id``, no
    ``family_id``. §18.6: "the link table is not one option among two, it is
    the only representable shape". Student↔guardian stays ``student_guardians``
  * no second guardian reference and no relationship column on
    ``admission_requests`` — the admission record references *a* guardian, and
    the kind of relationship is an attribute of the student link (§18.5)
  * no ``payer_id``, ``is_payer``, ``billing_*``, ``balance`` or ``discount_*``
    anywhere — §18.7 ships the party model with no financial hook, and family
    billing plus the sibling discount stay NOT_DECIDED (OD-8, GD-12, E-14,
    GOV-10)
  * no ``family_id``, no ``families``/``households`` table, no sibling count
  * no permission-catalogue row — §18.9 authorizes **zero** new codes
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import context, op

revision = "b8c9d0e1f2a3"
# ACT-26's revision — the single head at implementation, verified with
# ``alembic heads`` before writing this file. The ordering is mandatory rather
# than conventional: plan ACT-27 field 13 records that "the FK has no target
# until ``guardians`` exists".
down_revision = "a7b8c9d0e1f2"
branch_labels = None
depends_on = None

_TABLE = "admission_requests"
_COLUMN = "guardian_id"


def _is_postgresql() -> bool:
    return context.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    """Add the nullable identity-only guardian reference (ADR-037 §18.6)."""
    op.add_column(
        _TABLE,
        sa.Column(_COLUMN, sa.String(length=36), nullable=True),
    )

    if _is_postgresql():
        op.create_foreign_key(
            "fk_admission_requests_guardian_id",
            _TABLE,
            "guardians",
            [_COLUMN],
            ["id"],
        )


def downgrade() -> None:
    """Drop the FK, then the column. The two free-text columns are untouched
    on the way down as well — this revision never owned them."""
    if _is_postgresql():
        op.drop_constraint(
            "fk_admission_requests_guardian_id", _TABLE, type_="foreignkey"
        )

    op.drop_column(_TABLE, _COLUMN)
