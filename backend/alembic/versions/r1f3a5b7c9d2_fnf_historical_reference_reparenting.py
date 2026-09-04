"""EDUNOVA MAS FNF historical-reference re-parenting (RATIFIED 2026-08-20).

Implements the ratified legacy-reference policy
(governance/EDUNOVA_MAS_FNF_HISTORICAL_REFERENCE_POLICY_RATIFICATION.md):

* associates the existing FNF Curriculum (id 72e52f35-..., code ``FNF``) with
  the ratified Family and Friends Program (id 0e219b47-...);
* does NOT create a second FNF Curriculum (exactly one remains);
* does NOT merge ``eng`` with Family and Friends (eng stays a distinct
  Program);
* does NOT touch the three historical records (Group G-ENG1 + 2 enrollments),
  which remain valid LEGACY REFERENCES anchored ``eng -> FNF -> L1``;
* the Program -> Curriculum -> Level consistency invariant continues to apply
  ONLY to NEW operational records (enforced at group-create time in
  ``app/application/group/handlers.py`` ``_ReferenceValidator``); existing
  historical groups are never re-validated, so they stay readable/valid.

Pure data UPDATE — no schema change, no new column, no FK change, no tenant
column added. Safe and reversible on PostgreSQL and SQLite.

Upgrade:   reparent the FNF Curriculum to Family and Friends.
Downgrade: revert the FNF Curriculum to eng.
"""

from alembic import op
import sqlalchemy as sa

revision = "r1f3a5b7c9d2"
down_revision = "q1b2c3d4e5f6"
branch_labels = None
depends_on = None

# RATIFIED identity (verified in the ratification pre-flight).
_FNF_CURRICULUM_ID = "72e52f35-b6ab-411f-8790-d4c663d9acda"  # code 'FNF'
_FNF_PROGRAM_ID = "0e219b47-f946-4b9d-81a7-0cc6984a121e"  # Family and Friends
_ENG_PROGRAM_ID = "b5c46d6f-2185-40a2-86a8-fd09b83c0b8c"  # ENGLISH (distinct)


def upgrade() -> None:
    op.execute(
        sa.text(
            "UPDATE curricula SET program_id = :fnf "
            "WHERE id = :cid AND code = 'FNF'"
        ).bindparams(fnf=_FNF_PROGRAM_ID, cid=_FNF_CURRICULUM_ID)
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            "UPDATE curricula SET program_id = :eng "
            "WHERE id = :cid AND code = 'FNF'"
        ).bindparams(eng=_ENG_PROGRAM_ID, cid=_FNF_CURRICULUM_ID)
    )
