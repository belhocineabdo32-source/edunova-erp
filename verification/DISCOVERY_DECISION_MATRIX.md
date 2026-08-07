# Classes — Discovery Decision Matrix

| | |
|---|---|
| **Program** | BCMP-012 Phase 0 (READ ONLY — comparisons only; the ADR phase decides) |
| **Date** | 2026-08-06 |

---

## Decision D-1 — Treatment of the Classes boundary

**Question:** When Classes enters the modernization pipeline, what is the ratified treatment of the boundary?

### Option A — Full one-BC modernization (standard pipeline)

Modernize Classes as its own bound, single-writer context: modern surface mirrors the current catalog (1:1 later, after ADR), additive `tenant_id`+`version`, R-1 delete verdict (guarded soft-terminal), code-uniqueness dual-enforced by the pre-existing DB unique, program/year existence probes, per-school scoping, seed family trimmed to 3 codes, DELETE → 405, dedicated test surface added.

**Option B — Frozen legacy retention (do nothing)**

Keep the legacy `ClassService/classes_router` live as-is (like the pre-BCMP frozen readers) and retire Classes from the pipeline; only consume-data future context anchors reference the table by id.

**Option C — Fold Classes into a wider context (e.g., Groups or "Teaching cohorts")**

Treat Class as an attribute of Group (or of a new combined container) and migrate/merge rows.

---

## Evaluation (D-1)

| Criterion | A (one-BC) | B (frozen legacy) | C (merge into Group/other) |
|---|---|---|---|
| Business simplicity | Medium — one more small context | High | **Low** — merging two distinct vocabularies (class vs group; level/status/subject vs class) |
| Operational cost | Medium (1 migration + 1 domain) | Conflict with program invariants (program_repository already a legacy reader that must die) | High — contractor merge + data rewrite |
| School flexibility | High — modern classes can be extended (future shift/room?) | Low — legacy forever | Low — group forced to carry extra vocab |
| Migration risk | **Low** — 0 rows, 0 children, single-table | Low cost but **dead-end** — blocks future needs & leaves the R-1 divergence live | **B » C** — data rewrite, cross-BC ownership violation |
| DDD alignment | High — 1 aggregate 1:1 the catalog | Low | Low — no concept-ownership clarity |
| Certification impact | Standard, small surface; 0 children → clean | none | breaks R-3 boundaries of the certified group |
| Future scalability | High — a Rooms/timetable expansion has a natural home | none | none |
| Tenant compatibility | High — additive tenant_id per ADR-027 | not addressed | violates group's own tenants semantics |

## Recommendation

**Option A — one-BC modernization.** Every criterion either wins or ties; the
"cost" item is the *least* because the catalog is trivial (14 columns, 0
rows, unique pre-existing, zero children). D-1 verdict: **A**.

---

## Additional comparisons produced only where mandated (architectural impact).

The below are the *only* architectural-impact questions raised; the ADR phase
will formalize them with the same matrix discipline.

### D-2 — Delete treatment (impact: API + permission)

| | A: reject/soft-terminal (is_active-only) | B: keep hard delete | C: close states |
|---|---|---|---|
| Simplicity | high (1 attr) | high | low (a state machine for 0 children) |
| Safety | **high** (no physical loss; R-1 pattern) | medium (the only way to lose rows; leaves 404-spoor) | medium |
| Migration risk | low | low — but reconciles exactly-opposite of the program | medium |
| Certification | matches ADR-036/037/038 pattern | **fails to match** | over-engineered |

▶ **Recommend A** (delete rejected; deactivation via `is_active`; DELETE 405;
`.delete` permission not seeded — matches ADR-036 R-1/ADR-037 R-1).

### D-2 — FK anchors (identity only)

Keep program_id + academic_year_id as NOT NULL identity FK anchor with
same-tenant existence probes, exactly like the modern anchors in enrolled
Contracts (ADR-033/034 precedent). Alternative — drop academic_year_id —
rejected: it is the backbone of the year-close guard (academic year cannot
close while rows exist, R-3).

➡️ Recommendation: keep both anchors identity-only.

### D-3 — Uniqueness (impact: additive vs founded)

DB unique `uq_class_code_per_school(school_id, code)` **already exists**
(E-1). Recommendation: no unique to add — dual enforcement (app 409 +
DB unique), the ADR-036/037 R-2 precedent.

### D-4 — Capacity policy

No relationship between capacity and any actual count exists (nothing
references classes). Recommendation: keep the boundary value as-is
(nominal bound ≥1); enforcement of "capacity ≥ headcount" would be invented
(a D1-style prohibition) — skip.

---

## Certification (of this discovery)

These are **read-only comparisons**. They do not implement, design, or
decide; the ADR (next phase) will formally adopt/adapt them.

**✓ Decision matrix recorded (D-1..D-4; recommendations: A / keep / keep / skip).**