# BCMP-003 — Discovery Report (Bounded Context: Group)

| | |
|---|---|
| **Program** | Business Context Modernization |
| **BC** | Group (B+C — Bounded Context with legacy + frozen-BC consumers) |
| **Phase** | Phase 0 Discovery — **READ ONLY** (no code/schema/migration/doc changes) |
| **Standard** | `docs/governance/BCMP_EXECUTION_STANDARD.md` |
| **Prerequisites** | ADR-028 · ADR-029 (precedent) · BCMP-001/002/002A/002AR · BCMP-PROGRAM-001 |
| **Method** | Live evidence: production model + migrations + live-PG `pg_tables`/`information_schema` + full import/consumer tracing |
| **Date** | 2026-08-02 |

---

## 1. Verdict

**⛔ STOP GATE HIT — CRITICAL risk found (R-1: irreconcilable island layer built on a fictional schema; R-2: island aggregate violates ADR-027).**

**No Phase 1 (implementation) may start.** The mandatory next stage per the Execution Standard is the **Architecture Decision**: a Group domain-extension ADR (ADR-030) that (a) anchors the DDD catalog to the *production* `groups` table, and (b) ratifies retirement of the three unwired island layers.

---

## 2. Executive facts

1. **Production `groups` table (live-PG verified)** — 16 columns: `id, school_id(FK schools), subject_id(FK subjects), program_id(FK programs), level_id(FK levels), code, name, branch, min_capacity, max_capacity, status(PG enum "groupstatus": PLANNING/OPEN/ACTIVE/PAUSED/COMPLETED/ARCHIVED), is_active, created_at, created_by, updated_at, updated_by` + `uq_group_code_per_school` + 4 indexes. Matches `app/models/group.py` and migration `ff5db1e83255` exactly.
2. **A pre-existing DDD "island" targets a FICTIONAL schema** (commits `3503b17`, `1e4399f`): `app/domains/group/`, `app/application/group/`, `app/infrastructure/persistence/group/` describe `name/status("PLANNED")/program_code/program_name/level_code/level_name/capacity/tuition_amount/version` + **4 tables (`group_teacher_assignments`, `group_schedule_assignments`, `group_tuition_history`, `group_capacity_history`) that do NOT exist in live PG** (verified via `pg_tables`). Status vocabulary (PLANNED/ACTIVE/INACTIVE/CLOSED/CANCELLED) does not match the production enum.
3. **A second island** `app/domains/academic/group/` (academic rebuild, commit `3503b17`) is consumed **only** by `tests/domains/shared/test_read_repository.py`.
4. **The island is 100% unwired at runtime**: `app/main.py` mounts only the legacy `groups` router; no router or DI container instantiates any `application/group` handler; `application/group` exists only as a package export in `app/application/__init__.py`.
5. **121 tests** (`tests/domains/group` + `tests/application/group` + `tests/infrastructure/group`) assert the island's fictional behavior against a sqlite-only `metadata.create_all` of the fictional schema.
6. **Legacy production surface is healthy**: `GroupService` tenant-guards all 5 operations, validates subject/program/level same-school + level↔program consistency, validates capacity, enforces per-school code uniqueness; API (5 endpoints) is permission-gated (`groups.view/create/update/delete`) and tenant-scoped (post-BCMP-002 hardening).

## 3. Matrix 1 — Schema

| Aspect | Production (truth) | Island (`infrastructure/persistence/group`) | Verdict |
|---|---|---|---|
| Table | `groups` (16 cols, live-PG verified) | `groups` (11 cols — `name/status/program_code/program_name/level_code/level_name/capacity/tuition_amount/tuition_currency/version/…`) | **CRITICAL divergence** |
| Tenant | `school_id` (FK schools, NOT NULL, indexed) | **absent** | CRITICAL (ADR-027) |
| Identity | `code` + `uq_group_code_per_school` | `name` (no code, no unique constraint) | CRITICAL |
| Structure refs | `subject_id/program_id/level_id` FKs + validation | denormalized `*_code/*_name` strings | CRITICAL |
| Capacity | `min_capacity`/`max_capacity` (validated) | single `capacity` | divergence |
| Status | PG enum `groupstatus` (6 name-tokens) | String default `"PLANNED"` (5-token vocab) | CRITICAL (vocab freeze, RR-2) |
| Tuition | **not on groups** (finance BC territory) | `tuition_amount/currency` + history table | out-of-BC invention |
| Version | absent (needs additive per ADR-028 P4) | present (`version`) | additive in ADR-030 |
| Extras | — | 4 history/assignment tables (teacher/schedule/tuition/capacity) | **fictional — absent from PG** |

## 4. Matrix 2 — Lifecycle

| Aspect | Production | Island |
|---|---|---|
| States | PLANNING, OPEN, ACTIVE, PAUSED, COMPLETED, ARCHIVED (PG enum name-tokens) | PLANNED, ACTIVE, INACTIVE, CLOSED, CANCELLED |
| Transitions | legacy service sets `status` via update (no transition table; no gating) | `can_transition_to` matrix + terminal states (CLOSED/CANCELLED) |
| Events | none (no event sourcing) | 9 events (created/activated/closed/name_edited/teacher_assigned/schedule_assigned/tuition_adjusted/capacity_adjusted/merge_recommended) |
| Verdict | production is the contract; DDD statuses must equal PG name-tokens (zero-translation mapper, BCMP-002 §7.4 precedent) | fictional vocabulary — **must not survive** |

## 5. Matrix 3 — API

| Production (legacy, 5 endpoints) | Island (unwired handlers) |
|---|---|
| `GET /groups` (list, tenant) · `GET /groups/{id}` · `POST /groups` (201) · `PUT /groups/{id}` · `DELETE /groups/{id}` (204) — all permission-gated + tenant-scoped | create/activate/close/cancel/edit_name/assign_teacher/assign_schedule/adjust_tuition/adjust_capacity/recommend_merge — **never mounted** |
| Verdict: BCMP-003 preserves the 5 legacy endpoints verbatim (strangler window); additive endpoints only per the ratified ADR-030 catalog (e.g., status transitions), following the BCMP-002 router pattern (error-mapping table, 422 parity, 409 for conflicts, 404/403 tenant discipline) | no runtime surface to preserve |

## 6. Matrix 4 — Repository

| Aspect | Production (legacy) | Island infra |
|---|---|---|
| Writes | `add/update/delete` via UoW; service-level tenant guard on every op | sqlite-only tests, fictional metadata |
| Reads | `get_by_id`, `get_by_code(school, code)`, `exists_code`, `list_by_school` (all school-scoped) | N/A (unwired) |
| Concurrency | none (last-write-wins) | `version` column + token pattern (island pattern is *right*, schema is wrong) |
| Test substrate | — | `sqlite:///:memory:` + `metadata.create_all` of fictional tables → **tests validate nothing real** (D3 violation) |
| Verdict | tenant-scoped legacy repo is the baseline; BCMP-003 delivers tenant-scoped DDD repo (P3: `_scoped`, unscoped refusal, version-guarded update → ConflictError → 409, commit-free) | **must be retired** |

## 7. Matrix 5 — Data Mapping (production → DDD target)

| Production field | DDD target | Translation |
|---|---|---|
| `school_id` | `tenant_id` | zero (ADR-027) |
| `subject_id/program_id/level_id` | same (FK identity) | zero — aggregate references, validated same-school (preserve legacy invariant) |
| `code` | `code` + `GroupCode` VO | zero (island's name-only model discarded) |
| `min_capacity/max_capacity` | same | zero (capacity invariant preserved: min ≤ max; occupancy checks need enrollment counts — ADR decision) |
| `status` (PG name-tokens) | DDD enum with IDENTICAL member names | zero translation (BCMP-002 §7.4 precedent: storage vocabulary = enum NAMES) |
| `is_active` | derived or kept? | ADR decision (legacy parity suggests keep stored) |
| `branch`, `created_by/updated_by` | kept | zero (platform-wide unpopulated — Obs-4 analog) |
| `version` | ConcurrencyToken | additive column (ADR-028 P4) |
| island-only tuition/schedule/teacher/history | **not in production** | out-of-BC (finance/teaching territory — BCMP-005); no fabrication allowed |

**Result: no "unfillable" field** when anchored to production. Every island-only field is an *invention* to discard, not a gap to fill.

## 8. Matrix 6 — Tenant

- `school_id` = `tenant_id` (ADR-027), zero translation; legacy service tenant-guards all 5 ops; API passes `get_current_tenant`.
- **Island aggregate has NO tenant/school concept** — wiring it would violate ADR-027 (CRITICAL).
- DDD repo must enforce P3 scoping on every read/write (BCMP-002 pattern); `list_by_school` → tenant-scoped list; ownership probe → 404.
- `lessons.tenant_id` (BCMP-001) and `enrollment_group_assignments.tenant_id` (BCMP-002) already prove cross-BC tenant discipline for group references.

## 9. Matrix 7 — Risk Register (BCMP-003)

| ID | Severity | Risk | Evidence | Mitigation |
|---|---|---|---|---|
| **R-1** | **CRITICAL** | Island layers (3 packages + 121 tests) built on fictional schema; would mislead or silently break if wired | live-PG: 4 tables absent; 11-col vs 16-col; vocab mismatch | **STOP** → ADR-030; retire islands with the ADR's ratification |
| **R-2** | **CRITICAL** | Island aggregate lacks tenant — ADR-027 violation | entity fields (no school_id/tenant_id) | retire; never wire |
| R-3 | HIGH | `DELETE /groups/{id}` → FK violation (lessons.group_id NOT NULL FK; ega; learning_sessions; enrollments.current_group_id) → unhandled IntegrityError 500 | `delete_group` deletes unconditionally; no reference check | 409 mapping (ConflictError pattern) + reference inventory in the new repo; BCMP-002R F-3 discipline |
| R-4 | HIGH | 121 island tests + read_repository academic fixture create false confidence (2,496 baseline inflated) | test collection counts | retire island tests with ADR-030; swap read_repository fixture to a production-anchored entity; recompute baseline |
| R-5 | MED | Status vocabulary freeze: any DDD enum must equal PG `groupstatus` name-tokens; `is_active` semantics overlap `status` (ACTIVE vs COMPLETED/ARCHIVED) | PG enum; legacy model dual flags | ADR-030 defines equivalences explicitly (e.g., is_active derived from status? decision) |
| R-6 | MED | Cross-BC group identity freeze: lessons/ega/sessions/enrollments reference `groups.id`; `attendance_service` compares `enrollment.current_group_id != session.group_id` at runtime | FK + service code | identity never changes; no id re-issuance; deletion guarded (R-3) |
| R-7 | MED | Adjacent islands: `app/application/assessment/` (ListAssessmentsByGroupHandler) and finance `GroupPriceSet` event (no producer) reference group semantics | imports traced | out of BCMP-003 scope; recorded for BCMP-004/005 |
| R-8 | LOW | `groupstatus` enum members immutable (PG<16 limitation, BCMP-002 precedent) | BCMP-002 migration notes | no enum member changes planned; name-tokens already complete for the 6-state contract |

## 10. D1 — ACL Requirements (per shared table)

| Table | Divergent fields | Translator | Location (never `app/domains/`) |
|---|---|---|---|
| `groups` | `school_id`→`tenant_id` (zero-translation alias) | mapper (BCMP-002 §7.4 pattern) | `infrastructure/persistence/group/group_mapper.py` |
| `groups.status` | PG name-tokens ↔ DDD enum (identical members — zero translation) | mapper | same |
| `groups.min_capacity/max_capacity` | same-name, validated | none | — |
| `enrollment_group_assignments.group_id` / `lessons.group_id` / `learning_sessions.group_id` / `enrollments.current_group_id` | **no translation** — frozen consumers read raw ids | none (identity freeze, R-6) | — |
| island-only tables | not in production | — | retired |

**ACL requirement: minimal** — a single mapper for `groups`, exactly the BCMP-002 pattern. The heavy lifting is *retirement*, not translation.

## 11. D2 — Writer/Consumer Inventory

| Table | Writers | Readers / referencers |
|---|---|---|
| `groups` | **legacy GroupService only** (create/update/delete, tenant-guarded) | `enrollments.current_group_id` (legacy model, nullable FK) · `enrollment_group_assignments.group_id` (BCMP-002 DDD, FK) · `learning_sessions.group_id` (teaching, frozen) · `lessons.group_id` (teaching DDD BCMP-001, NOT NULL FK, tenant-scoped) · attendance (runtime compare `enrollment.current_group_id != session.group_id`) · assessment layer (query-only) |
| island 4 tables | nobody (fictional) | island tests only |

**Consequence:** single-writer stays true (ADR-028); cut-over = replace legacy service writer with DDD repo writer under the same 5 endpoints; frozen-BC readers never notice (identity + vocabulary frozen).

## 12. D3 — Test-Substrate Parity

| Capability | sqlite | PG (live) | BCMP-003 requirement |
|---|---|---|---|
| `groupstatus` enum name-tokens | VARCHAR (no enum) | native enum | **live-PG smoke mandatory** (B+C per R-2); assert enum_range values = 6 tokens |
| `uq_group_code_per_school` | works | works | parity test both dialects (BCMP-002 P6 precedent) |
| FK identity (lessons/ega/sessions) | enforced (needs PRAGMA) | enforced | parity: delete-guard 409 test |
| version concurrency | works | works | parity both dialects |

## 13. STOP GATE Record & Remediation Direction

**STOP trigger:** R-1 + R-2 (CRITICAL). Implementation against the island would produce a BC that fails live verification; implementation against production without an ADR would violate ADR-021/ADR-028.

**Remediation (recommended): Option X — Group domain-extension ADR (ADR-030)**, per the Execution Standard's Architecture Decision stage:
1. Ratify the **production-anchored Group catalog**: aggregate (id, tenant_id, subject/program/level refs, code/name/branch, min/max_capacity, status 6-token enum, is_active, audit), commands, events (each carrying `tenant_id`/§7.3 payloads — the F-1 lesson), transitions, invariants (§6.5-style open-invariant: OPEN+ACTIVE capacity checks), equivalences (status↔is_active).
2. Ratify **island retirement**: delete `app/domains/group/`, `app/domains/academic/group/`, `app/application/group/`, `app/infrastructure/persistence/group/` + their 121 tests; swap the `tests/domains/shared/test_read_repository.py` fixture to a production-anchored entity; recompute the test baseline in the ADR's acceptance criteria.
3. Ratify **additive schema** (single migration): `groups.version` (+ backfill 1), `groups.tenant_id` — *if* a dual-tenant read path is ever needed (production already has `school_id`; BCMP-002 precedent says tenant_id additive column + backfill; decision in ADR-030), partial unique index only if a new invariant needs it (e.g., one open group per (school, subject, level, code) — parity both dialects).
4. **No tuition/schedule/teacher fields** — out-of-BC; finance/teaching own those concepts (BCMP-004/005).
5. Gates per standard: G1 (domain-freeze diff — only `app/domains/group/` replaced by ADR-ratified content), G2 (live-PG smoke), G3–G8.

**Not required:** Option Y dual-write bridge (single writer exists — no second writer to bridge); Option Z descope (B-only would still require the same retirement + ADR; the roadmap's B+C for Group is retained).

## 14. Next Stage

| Stage | Artifact |
|---|---|
| Architecture Decision | `docs/architecture/adr/ADR-030-group-domain-extension.md` (catalog + retirement + additive schema) |
| Implementation (after APPROVED) | `verification/BCMP-003_IMPLEMENTATION_REPORT.md` + `BCMP-003_CERTIFICATION_REPORT.md` |
| Independent Review | `verification/BCMP-003R_CERTIFICATION_REVIEW.md` |

---

*Discovery performed 2026-08-02. Read-only — this report is the only artifact created; no code, schema, migration, documentation, or commit was modified.*
