# ADR-030 — Group Domain Modernization Strategy

| | |
|---|---|
| **Status** | **APPROVED** |
| **Program** | EduNova ERP — Business Context Modernization |
| **Architecture baseline** | LOCKED |
| **Prerequisites** | ADR-021 · ADR-025 · ADR-026 · ADR-027 · ADR-028 · ADR-029 · BCMP Execution Standard · BCMP-003 Discovery (STOP GATE HIT) |
| **Source of truth** | `verification/BCMP-003_DISCOVERY_REPORT.md` (findings R-1…R-8, matrices 1–7, D1–D3). Every decision below references Discovery evidence; nothing is invented. |
| **Scope** | Governance only. No implementation, no schema migration, no code. |
| **Date** | 2026-08-02 |

---

## 1. Context

BCMP-003 Discovery (Phase 0, READ-ONLY) verified the production `groups` table against live PG and discovered a pre-existing DDD **island** built on a fictional schema. The STOP GATE was hit (CRITICAL R-1/R-2). This ADR resolves every Discovery finding and ratifies the production-aligned modernization catalog, unblocking BCMP-003.

**Production truth (Discovery §2, Matrix 1):** `groups` = 16 columns — `id, school_id(FK schools), subject_id(FK subjects), program_id(FK programs), level_id(FK levels), code, name, branch, min_capacity, max_capacity, status(PG enum "groupstatus": PLANNING/OPEN/ACTIVE/PAUSED/COMPLETED/ARCHIVED), is_active, created_at, created_by, updated_at, updated_by` + `uq_group_code_per_school` + 4 indexes. Single writer: legacy `GroupService` (tenant-guarded, relationship/capacity/code-uniqueness invariants — Discovery §2.6, Matrix 4/6). Consumers freeze identity (Discovery D2): `enrollments.current_group_id`, `enrollment_group_assignments.group_id`, `learning_sessions.group_id`, `lessons.group_id` (NOT NULL), attendance runtime compare.

---

## 2. Discovery Findings — Root Cause / Impact / Decision

| # | Finding (severity) | Root cause | Impact | **Decision** |
|---|---|---|---|---|
| **R-1** | Island layers built on fictional schema (CRITICAL) | Pre-existing commits `3503b17`/`1e4399f` designed against a hypothetical shape (11-col table, 4 history tables absent from live PG) | Any wiring would fail live verification or silently corrupt state; 121 tests assert fiction | **RETIRE all three island layers + 121 tests** (Island Retirement Matrix §7) |
| **R-2** | Island aggregate has no tenant (CRITICAL) | Island modeled before ADR-027 tenant strategy | ADR-027 violation; multi-tenant breach if ever wired | **RETIRE; never wire.** DDD aggregate carries `tenant_id` (this ADR §4); repository P3-scoped |
| **R-3** | DELETE `/groups/{id}` → unhandled FK IntegrityError 500 (HIGH) | `delete_group` deletes unconditionally; consumers reference `groups.id` (Discovery D2) | 500s on referenced groups; no API contract | **Reference-guard → ConflictError → 409** (BCMP-002 ConflictError pattern); reference inventory in repository (§5) |
| **R-4** | 121 island tests inflate false confidence (HIGH) | Island tests validate a schema that does not exist | Baseline 2,496 includes fiction | **Retire 121; recompute baseline** (Test Baseline Reconciliation §8, G5 gate) |
| **R-5** | Status vocabulary freeze + `is_active` overlap (MED) | PG enum name-tokens vs island vocab; legacy dual flags | Divergence if DDD uses different tokens | **DDD enum = exact PG name-tokens (zero translation, §4/§6); `is_active` kept as stored legacy-parity attribute, no derived semantics** |
| **R-6** | Cross-BC group identity freeze (MED) | lessons/ega/sessions/enrollments/attendance reference `groups.id` | Id re-issuance or vocabulary change breaks frozen BCs | **Identity immutable; storage vocabulary frozen; deletion guarded (R-3)** |
| **R-7** | Adjacent islands (assessment layer, finance `GroupPriceSet` no-producer) (MED) | Separate pre-existing efforts | Out of scope, but must not be confused with Group BC | **Recorded; excluded from BCMP-003; revisit in BCMP-004/005** |
| **R-8** | PG enum immutability PG<16 (LOW) | Enum members cannot drop on PG<16 (BCMP-002 precedent) | Future state consolidation costly | **6-state contract complete; no member changes planned; any change requires new ADR** |

---

## 3. Decision Matrix

| Finding | Decision | Rationale | Affected layers | Certification impact |
|---|---|---|---|---|
| R-1 | Retire islands | Fictional schema proven by live PG (`pg_tables`); zero runtime consumers (Discovery §2.4) | `app/domains/group/`, `app/application/group/`, `app/infrastructure/persistence/group/`, `app/domains/academic/group/` | Test baseline recompute (R-4); no runtime surface change |
| R-2 | Retire; DDD has tenant_id | ADR-027 mandatory | same + new aggregate | ADR-027 compliance restored |
| R-3 | Delete-guard → 409 | Consumers freeze identity (D2); legacy 500 is a defect | repository, router error map, tests | API contract: DELETE referenced → 409 |
| R-4 | Baseline recompute | G5 gate; honest metrics | tests | BCMP-003 report shows arithmetic |
| R-5 | Name-token enum; stored is_active | RR-2 vocabulary freeze; no derived semantics invented | mapper, value object | zero-translation mapper (BCMP-002 §7.4 precedent) |
| R-6 | Identity freeze | Frozen readers (D2) | none (contract) | storage vocabulary = contract |
| R-7 | Excluded | Scope discipline | none | none |
| R-8 | 6-state contract frozen | PG<16 limitation | none | none |

---

## 4. Domain Catalog — Group aggregate (production-aligned)

**Identity:** `GroupId` (uuid string, matches `groups.id`). Business key: `code`, unique per tenant (`uq_group_code_per_school` — production invariant).

**Attributes (all mapped 1:1 to production columns):**

| Attribute | Type | Source column | Notes |
|---|---|---|---|
| `id` | GroupId | `id` | identity |
| `tenant_id` | str | `school_id` | ADR-027: zero translation (school_id **is** tenant_id); both columns kept, mapper guarantees `school_id == tenant_id` |
| `subject_id` / `program_id` / `level_id` | str | same | FK identity; same-tenant validation invariant |
| `code` | GroupCode VO | `code` | ≤20 chars; tenant-unique |
| `name` | str | `name` | ≤100 chars |
| `branch` | str \| None | `branch` | optional |
| `min_capacity` / `max_capacity` | int | same | invariant min ≤ max |
| `status` | GroupStatus enum | `status` | **member names = PG enum name-tokens exactly** (PLANNING, OPEN, ACTIVE, PAUSED, COMPLETED, ARCHIVED) |
| `is_active` | bool | `is_active` | stored legacy-parity attribute; **no derived semantics** (R-5) |
| `created_at/updated_at/created_by/updated_by` | audit | same | passthrough (platform-wide unpopulated — BCMP-001R Obs-4 analog) |
| `version` | ConcurrencyToken | `version` | **additive column** (ADR-028 P4) |

**Ownership:** the aggregate owns its state and transitions. References to subjects/programs/levels are validated same-tenant at write time (legacy invariant preserved, Discovery Matrix 5). Occupancy (count of active assignments) is **not** part of the aggregate (no such column in production; capacity is a declaration, not a count — no invented concept).

**Invariants (dual-enforced, P6):**
1. `min_capacity ≤ max_capacity` — application check + (existing) schema allows; enforced at create/update.
2. `code` unique per tenant — application check + existing `uq_group_code_per_school` (production index).
3. `level.program_id == program_id` and all refs same-tenant — application check (legacy `_validate_relationships`).
4. Status transitions per §5 matrix — application check (no new DB constraint needed; vocabulary frozen).
5. Tenant isolation on every read/write — repository P3 scoping.

**No new DB unique index** (no invented invariant): the only uniqueness is `uq_group_code_per_school`, already in production.

---

## 5. Lifecycle (official, production-derived)

**States** = PG enum `groupstatus` name-tokens, exactly: `PLANNING` (initial), `OPEN`, `ACTIVE`, `PAUSED`, `COMPLETED`, `ARCHIVED` (terminal).

**Transitions (ratified matrix):**

| From \ To | OPEN | ACTIVE | PAUSED | COMPLETED | ARCHIVED |
|---|---|---|---|---|---|
| PLANNING | ✅ | ❌ | ❌ | ❌ | ❌ |
| OPEN | — | ✅ | ❌ | ✅ | ❌ |
| ACTIVE | ❌ | — | ✅ | ✅ | ❌ |
| PAUSED | ❌ | ✅ | — | ✅ | ❌ |
| COMPLETED | ❌ | ❌ | ❌ | — | ✅ |
| ARCHIVED | ❌ | ❌ | ❌ | ❌ | — (terminal) |

**Guards / business rules:**
- Only `PLANNING → OPEN` (group becomes available for enrollment).
- `OPEN/ACTIVE/PAUSED → COMPLETED` (finished); `COMPLETED → ARCHIVED` (terminal, read-only).
- **Rejected transitions** (explicit, → 422): any backwards jump (e.g., `ACTIVE → OPEN`), `ARCHIVED → *`, any transition from/to an unlisted pair, and self-transitions.
- `DELETE` is allowed only in `PLANNING`; referenced groups (R-3) → 409 regardless of state.

**Commands:** `CreateGroup`, `UpdateGroup` (details: name/branch/capacity/code/refs; **status field preserved for legacy-parity of the PUT contract**), `TransitionGroup` (status change, matrix-gated — additive `POST /groups/{id}/status`), `DeleteGroup` (reference-guarded), `ListGroups`/`GetGroup` (tenant-scoped queries). Five legacy endpoints preserved verbatim (Discovery Matrix 3); one additive endpoint.

---

## 6. Event Catalog (public, v1)

Every event carries `group_id` + `tenant_id` (ADR-027 ambient context, ADR-029 §7.3 analog: aggregate id + tenant + mutated refs). **Consumers: none in-tree today** (no subscribers; outbox-ready). Contract frozen for future BCs (BCMP-004/005).

| Event | Publisher | Payload | Version |
|---|---|---|---|
| `GroupCreated` | `Group.create` | group_id, tenant_id, subject_id, program_id, level_id, code, name, branch, min_capacity, max_capacity, status | v1 |
| `GroupUpdated` | `Group.apply_update` | group_id, tenant_id, changed: {field: (old, new)} (name/branch/code/min_capacity/max_capacity/subject_id/program_id/level_id) | v1 |
| `GroupStatusChanged` | `Group.transition` | group_id, tenant_id, old_status, new_status | v1 |
| `GroupDeleted` | delete flow (repo-level guard, aggregate publishes before removal) | group_id, tenant_id | v1 |

No per-transition events (one `GroupStatusChanged` — production has one status field; not inventing event proliferation). No tuition/schedule/teacher events (out-of-BC, R-7).

---

## 7. Persistence (additive only — ADR-028 §9)

Single migration `bcmp003_group_modernization`:

| Change | Type | Notes |
|---|---|---|
| `groups.version` INTEGER NOT NULL server_default '1' | ADD | ConcurrencyToken (P4); backfill not needed (default) |
| `groups.tenant_id` STRING(36) NOT NULL server_default '' | ADD | backfilled `UPDATE groups SET tenant_id = school_id`; BCMP-002 precedent (same pattern as `d3e8b5f1a902`) |
| `ix_groups_tenant_id` | ADD INDEX | P3 scoping |
| nothing else | — | no drops, no renames, no enum changes, no new constraints (R-8) |

`school_id` retained for legacy consumers (relationships/legacy repo); mapper enforces `school_id == tenant_id` on every write (single writer — no drift). Downgrade: drop index + 2 columns (enum untouched). **No breaking changes.**

## 8. ACL

**Decision: NO ACL required.** Rationale: the DDD catalog is *identical* to production (same fields, same enum name-tokens, `school_id`≡`tenant_id` alias = identity mapping, not translation). There is no divergent vocabulary to protect — unlike enrollment (§7.4 equivalences), groups require a **zero-translation mapper** (P5: mapping in `infrastructure/persistence/group/group_mapper.py`; never in `app/domains/`). If a future BC introduces divergent group semantics, a new ADR introduces the ACL then (lifetime/removal conditions defined in that ADR).

## 9. Island Retirement Matrix

| Layer | Decision | Evidence |
|---|---|---|
| `app/domains/group/` (aggregate + 9 events + 4 history entities) | **RETIRE** | fictional vocab (PLANNED…), no tenant (R-2), 11-col shape (R-1) |
| `app/application/group/` (handlers/commands/dtos/queries) | **RETIRE** | unwired (Discovery §2.4); imports retire with domain |
| `app/infrastructure/persistence/group/` (table/mapper/repo) | **RETIRE** | `group_table.py` 4 history tables absent from live PG; sqlite-only tests (D3 violation) |
| `app/domains/academic/group/` | **RETIRE** | consumed only by `tests/domains/shared/test_read_repository.py` fixture |
| `tests/domains/group/` (70) + `tests/application/group/` (33) + `tests/infrastructure/group/` (18) | **RETIRE** | 121 tests assert fictional behavior (R-4) |
| `tests/domains/shared/test_read_repository.py` (73) | **REWRITE fixture only** | swaps `AcademicGroup` → production-anchored aggregate (e.g., `Enrollment` or `Lesson`); file tests shared ReadRepository machinery — keep |
| island package exports in `app/application/__init__.py` / `app/domains/*/__init__.py` | **CLEAN** | remove island import lines |

Merge: none. Keep: none (nothing production-anchored exists in the island).

## 10. Test Baseline Reconciliation

| Item | Count | Disposition |
|---|---|---|
| Current baseline | 2,496 | as certified |
| Island tests removed | −121 | R-4 |
| read_repository fixture rewrite | ~0 (parametrization recomputed; count may shift ±small) | R-4 |
| New BCMP-003 tests (domain: create/update/matrix/delete-guard; application: handlers incl. TransitionGroup; infra: scoping/version/parity both dialects; API: 5 legacy + 1 additive + 409/422/tenant matrix) | +TBD at implementation | G5 |
| **New baseline** | **2,496 − 121 + TBD** | computed in BCMP-003 implementation report with per-file arithmetic (G5 gate) |

## 11. Runtime (single writer)

- **Legacy `GroupService` remains the sole writer** of `groups` until cut-over inside BCMP-003. **Parallel writes prohibited** (ADR-028 single-writer).
- Cut-over = atomically route the 5 existing endpoints through the new DDD handlers (same contract) + mount the 1 additive endpoint; legacy service becomes unreachable via API but is retained (zero-consumer audit decides removal, per P8 — likely retained for legacy `Group` model relationships, mirroring BCMP-002's legacy model retention).
- `app/models/group.py` retained additively (enrollment/learning-session relationships + legacy repo still reference it).

## 12. Roadmap

| Sprint | Scope | Exit |
|---|---|---|
| **BCMP-003** | Implementation per this ADR: island retirement (R-1/R-2/R-4) → additive migration (§7) → DDD domain (production-anchored §4–§6) → tenant-scoped repo + mapper → router (5 legacy + 1 additive) → cut-over → parity → certification 13/13 (ADR-028 §14) | `BCMP-003_IMPLEMENTATION_REPORT.md` + `BCMP-003_CERTIFICATION_REPORT.md`; gates G1–G8 |
| **BCMP-003R** | Independent review (READ-ONLY, mandatory B+C — R-2 of BCMP-PROGRAM-001) | `BCMP-003R_CERTIFICATION_REVIEW.md` |
| **BCMP-003A** | Corrective sprint (if findings; findings-only, STOP-before-implement) | `BCMP-003A_IMPLEMENTATION_REPORT.md` |
| **BCMP-003AR** | Focused review (OGR-001; certification restored only on PASS) | `BCMP-003AR_CERTIFICATION_REVIEW.md` |
| Commit | commit-per-sprint (standard stage 7) | clean tree |

## 13. Quality — compliance verification

| Requirement | Compliance |
|---|---|
| ADR-021 bounded exception | Exception names **only** `app/domains/group/` (rebuilt); zero files under `app/domains/shared/`; other BC domains untouched (G1) |
| ADR-025/026 | Identity/tenant primitives reused (`tenant_id`, shared event/result/aggregate machinery) |
| ADR-027 | `school_id` = `tenant_id` zero translation; every event carries `tenant_id` (§6); repo P3-scoped |
| ADR-028 | Additive-only schema (§7); strangler cut-over (§11); single-writer; ACL location rule (§8 — no ACL, zero-translation mapper); storage vocabulary frozen (R-5/R-6) |
| ADR-029 | Catalog format precedent: states/transitions/commands/events with §7.3 payloads; no unratified semantics (F-2 lesson — this ADR **is** the ratification) |
| Execution Standard | Discovery → STOP → ADR stage followed; P1–P11 applicable patterns; G1–G8 gates; artifact naming; commit-per-sprint |

## 14. Success Criteria

- [x] Every Discovery finding (R-1…R-8) resolved (Decision Matrix §3)
- [x] Production-aligned catalog approved (§4)
- [x] Lifecycle with guards + rejected transitions approved (§5)
- [x] Event catalog with tenant_id approved (§6)
- [x] Island retirement approved (§9)
- [x] Test reconciliation approved (§10)
- [x] **BCMP-003 UNBLOCKED**

---

**ADR-030 — APPROVED — Group Domain Modernization — FROZEN.** The catalog in §4–§6 and the retirement in §9 are the BCMP-003 contract. Any deviation requires an ADR amendment (A1 precedent).
