from __future__ import annotations

from sqlalchemy import Column, DateTime, MetaData, String, Table

# ADR-033 §20.6 (Amendment A2) item 4 — ``admission_placement_level_overrides``,
# **append-only**, one row per management override. Created by migration
# ``f6a7b8c4d5e6`` (ACT-24); FKs live in PG (core tables mirror shapes only).
#
# THE RULE, VERBATIM (§20.6): "**No UPDATE and no DELETE path may exist at any
# layer** — the §19.5 rule for ``admission_request_status_history`` applies here
# verbatim. An override never rewrites ``recommended_level_id``; it is recorded
# *beside* it, which is what OD-2's 'management may override' and ACT-24's
# acceptance criterion both require."
#
# Both halves are structural. *Beside, not over*: the override names its own
# ``overridden_to_level_id`` and the recommendation on
# ``admission_placement_results`` is left untouched — no code path at any layer
# writes that column after it is recorded. *Append-only*: the repository
# contract declares ``add`` and reads and nothing else, the entity has no
# mutators, no PATCH or DELETE route exists, and the UI offers no edit control.
# A changed mind is a NEW row. ACT-24 field 15 names the alternative — rewriting
# the recommendation, or opening an UPDATE/DELETE path — as the thing that
# destroys the audit trail OD-2 presumes.
#
# Rewriting the recommendation would also erase *what placement actually said*,
# which is the only evidence that management overrode anything at all.
#
# §20.10 item 5 leaves it undecided whether an override may itself be
# overridden. The table physically permits a second row (append-only tables
# always do); nothing above presents that as an operation, and no "current
# effective level" projection is computed anywhere — picking a winner among N
# rows is derivation, which §20.6 forbids.
#
# Tenant-by-construction (TI-1). **No ``version`` column** — an append-only log
# is never concurrently modified (``admission_notes`` /
# ``admission_management_decisions`` leaf precedent, §11).
metadata = MetaData()

admission_placement_level_overrides_table = Table(
    "admission_placement_level_overrides",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    # FK anchor to ``admission_placement_results.id``. NOT NULL: an override
    # that overrides no recommendation is not a record of anything.
    Column("placement_result_id", String(36), nullable=False),
    # §20.6 — FK anchor to ``levels.id``, NOT NULL. The level management chose;
    # the level placement recommended stays on the result row, unchanged.
    Column("overridden_to_level_id", String(36), nullable=False),
    # §20.6 — nullable String(2000). An override is valid without a reason; a
    # mandatory justification invents a rule the owner has not ratified.
    Column("reason", String(2000), nullable=True),
    # Ambient ICurrentUser identity, empty-safe, and the moment decided. §20.6
    # tables the pair without marking either NOT NULL — and marking one would
    # assert a constraint the amendment did not table — so both are nullable at
    # the schema, while ``PlacementLevelOverride.record`` always supplies
    # ``decided_at``. Every row this application writes therefore carries it.
    Column("decided_by", String(100), nullable=True),
    Column("decided_at", DateTime(timezone=True), nullable=True),
    # §20.6 — NOT NULL.
    Column("created_at", DateTime(timezone=True), nullable=False),
)
