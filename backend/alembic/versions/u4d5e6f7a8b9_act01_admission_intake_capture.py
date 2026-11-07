"""ACT-01 — ``admission_requests.gender`` and
``admission_requests.guardian_relationship``: the two intake captures that
make Admission the single operational student intake.

Additive and non-destructive (ADR-028). Two nullable columns on one table; no
other table, column, type, constraint or row is touched.

WHY THIS REVISION EXISTS. ACT-01 makes Admission the only operational path to
a new Student. Materializing a Student needs two values that are NOT NULL on
the Student side and that Admission did not capture:

  * ``students.gender`` — PG enum ``gender`` NOT NULL, labels MALE/FEMALE
    (ADR-037 §5 / R-8). ``CreateStudentCommand.gender`` is a required
    parameter with no default.
  * ``student_guardians.relationship`` — PG enum ``guardianrelationship`` NOT
    NULL, labels FATHER/MOTHER/OTHER (ADR-037 §18.5, Product Truth §4).
    ``LinkGuardianToStudentCommand.relationship`` is likewise required.

Neither could be supplied without inventing it, and the ratified import
mapping forbids exactly that for gender: *"Any unsupported/unknown source
value -> MANUAL_REVIEW"*, *"Do NOT silently fabricate a gender value"*
(``EDUNOVA_MAS_REGISTRATION_IMPORT_MAPPING_RATIFICATION.md`` §4). So the
values are CAPTURED at intake, which is what OWNER DECISION 1 and 2 direct.

WHAT THIS REVISION DOES
  1. ``ALTER TABLE admission_requests ADD COLUMN gender gender NULL``
  2. ``ALTER TABLE admission_requests ADD COLUMN guardian_relationship
     guardianrelationship NULL``

That is all. Specifically NOT done here:

  * **No CREATE TYPE.** Both PG enums already exist — ``gender`` from the
    legacy ``students`` table, ``guardianrelationship`` from ``a7b8c9d0e1f2``
    (ACT-26). This revision REUSES them, so ``create_type=False`` on both type
    objects and no ``.create()`` call: emitting a second CREATE TYPE is the
    DuplicateObject collision BCMP-006 hit live. Reuse is also the point —
    the value Admission captures is the value the Student BC stores, with no
    second vocabulary that could drift and no translation table.
  * **No ALTER TYPE ... ADD VALUE**, so no ``autocommit_block``
    (``a1b2c3d4e5f7``'s block is for extending a type; nothing is extended
    here). Three guardian labels and two gender labels, exactly as ratified —
    §18.5's "nothing else may be added to the type under this authorization"
    is honoured by adding nothing.
  * **No change to ``students.gender`` nullability** (OWNER DECISION 1,
    verbatim: "Do NOT make students.gender nullable"), and none to
    ``student_guardians.relationship`` (DECISION 2). This revision does not
    name either table.
  * **No FK, no index.** Both columns are enum-valued attributes, not
    references; nothing joins on them and nothing filters by them on a hot
    path. ``guardian_relationship`` is an attribute of the pair the
    ``guardian_id`` reference will form (§18.5) — the reference is the
    indexed thing, and it already exists from ``b8c9d0e1f2a3``.

NULLABLE IS THE PRESERVATION PROPERTY, AND THERE IS NO BACK-FILL. Every
admission request that predates ACT-01 keeps every value it had and reads back
with NULL in both new columns. NOT NULL would require inventing a gender for
each historical row, which is the fabrication §4 forbids; a DEFAULT would do
the same silently. OWNER DECISION 3 is explicit — *"Existing CONFIRMED
admissions that lack required intake information must NOT be backfilled by
inference or fabricated defaults. They remain CONFIRMED. Do not silently
mutate old records. Do not run a bulk data backfill."* — so this revision
executes no UPDATE at all, and the absence is handled where it belongs: the
materializer refuses and names what is missing, and the operator supplies it.

Contrast with the Program → Subject assignment that accompanies
``t3c4d5e6f7a8``. That revision is itself schema-only and writes no row; the
assignment was carried out separately by the owner-approved D1
data-configuration script (``scripts/assign_program_subjects_d1.py``), because
authoritative owner-supplied sources recorded the exact Subject of each named
Program, so that correction transcribed a decision that existed. No act
anywhere in the tree records the gender of a historical applicant.
Transcription was available there and is not available here, which is the
whole difference.

IDEMPOTENT / REVERSIBLE. Adding a nullable column is idempotent in effect at
the revision level, and the downgrade drops both columns and nothing else —
the captured values go with the columns, which are the only place they were
ever written. The two PG types survive the downgrade because this revision did
not create them and other tables depend on them.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "u4d5e6f7a8b9"
down_revision = "t3c4d5e6f7a8"
branch_labels = None
depends_on = None

_TABLE = "admission_requests"
_GENDER_COLUMN = "gender"
_RELATIONSHIP_COLUMN = "guardian_relationship"


def _gender_type() -> sa.Enum:
    """The EXISTING ``gender`` type (ADR-037 §5 / R-8) — reused, not created.

    ``create_type=False`` keeps ``add_column`` from emitting CREATE TYPE for a
    type the legacy ``students`` table already owns. On sqlite this compiles to
    VARCHAR, which is what lets the migration tests run there."""
    return sa.dialects.postgresql.ENUM(
        "MALE",
        "FEMALE",
        name="gender",
        create_type=False,
    )


def _relationship_type() -> sa.Enum:
    """The EXISTING ``guardianrelationship`` type — created by
    ``a7b8c9d0e1f2`` (ACT-26), reused here on the same terms as
    ``_gender_type``. Three labels; nothing added (§18.5)."""
    return sa.dialects.postgresql.ENUM(
        "FATHER",
        "MOTHER",
        "OTHER",
        name="guardianrelationship",
        create_type=False,
    )


def upgrade() -> None:
    """Add the two nullable capture columns. No type is created, no row is
    written, no other table is named."""
    op.add_column(
        _TABLE,
        sa.Column(_GENDER_COLUMN, _gender_type(), nullable=True),
    )
    op.add_column(
        _TABLE,
        sa.Column(_RELATIONSHIP_COLUMN, _relationship_type(), nullable=True),
    )


def downgrade() -> None:
    """Drop both columns. The two PG enum types are deliberately left in
    place: this revision did not create them, and ``students.gender`` /
    ``student_guardians.relationship`` still use them."""
    op.drop_column(_TABLE, _RELATIONSHIP_COLUMN)
    op.drop_column(_TABLE, _GENDER_COLUMN)
