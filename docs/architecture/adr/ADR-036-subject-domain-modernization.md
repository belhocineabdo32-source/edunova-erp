# ADR-036 — Subjects Domain Modernization Strategy

| | |
|---|---|
| **Status** | **APPROVED → FROZEN** |
| **Date** | 2026-08-05 |
| **Sprint** | BCMP-009 (Stage: Architecture Decision Record — Governance only) |
| **Business Context** | Subjects |
| **Source of truth** | BCMP-009 Discovery (verification/BCMP-009_DISCOVERY_REPORT.md) · live PostgreSQL · live repository · ADR-025…035 · BCMP-PC-001 |
| **Mode** | Governance only — zero code, zero migrations, zero schema, zero commits |
| **Unblocks** | BCMP-009 implementation (Subjects BC) |

**Verdict (Discovery STOP/GO):** STOP GATE HIT (ADR-028 Option D: "new domain
development is separately approved") → **this ADR**; GO GATE MET — single
evidence-backed context: **Subjects** (live `subjects` table; identity-anchor
semantics; 0 rows; 2 certified-BC anchors; live-seeded permission family;
wired-but-unmounted router).

---

## 1. Context

ADR-028 §1 lists four live legacy surfaces with **no DDD model**: `students`,
`classes`, `subjects`, `academic_years` — kept under the hardened legacy stack
(Option D) until separate approval. BCMP-009 Discovery identified `subjects` as
the next context on live evidence:

- Live table `subjects` (13 columns, **0 rows**, 4 indexes, 2 unique constraints,
  FK→`schools`); **no `version`, no `tenant_id`, no `was_deleted`, no enum**.
- **Cross-BC FKs from two CERTIFIED BCs**: `enrollments.subject_id`
  (BCMP-002), `groups.subject_id` (BCMP-003); FK delete action NO ACTION.
- **Live certified reader**: Group BC `_ReferenceValidator` (ADR-030 §4 invariant
  3 — subject/program/level must exist in the same tenant) reads `subjects` via
  legacy `SubjectRepository` at runtime.
- **Dead runtime surface with a documented gap**: `app/api/v1/subjects.py`
  (authored + permission-gated at ID-008A, `c5cf391`) is **never mounted**;
  OpenAPI = 0 subject paths; pending mount is an explicit `PROJECT_STATUS.yaml`
  `next_tasks` item.
- **Live-seeded permission family**: `subjects.view/create/update/delete` ×4 in
  `identity_role_permissions` (School Admin) — the only unmapped surface with a
  router-ready seeded family.
- **Zero runtime writers** (`SubjectService` unreachable), full 683-LOC legacy
  stack for strangler retirement.

---

## 2. Decision Matrix (Discovery findings → decisions)

| # | Finding (Discovery) | Root Cause | **Decision** | Affected Layers | Migration Impact | Certification Impact |
|---|---|---|---|---|---|---|
| **R-1** | `subjects.delete` permission + `DELETE /subjects/{id}` endpoint seeded | Legacy stack exposed physical delete; no terminal-state concept | **DELETE REJECTED.** No DELETE endpoint, no `subjects.delete` code in production gating. Replacement: **guarded deactivation** (`PUT /subjects/{id}` with `is_active=false`), soft-terminal per Finance precedent (`contractstatus` CANCELLED terminal, no delete codes). `subjects.delete` removed from the ratified seed family (de-scoped; live DB row superseded at implementation seed run) | API (router), Authorization (permission seed), Domain (lifecycle) | none (delete never mounted; no rows) | OpenAPI 113 → 117 methods (list/get/create/update only); 3 permission codes ratified |
| **R-2** | ORM `cascade="all, delete-orphan"` on `Subject.groups` / `Subject.enrollments` | Legacy convenience cascade authored pre-freeze | **CASCADES REMOVED.** `models/subject.py` relationships lose cascade directives; deletion path physically impossible at runtime per R-1; DB FKs (NO ACTION) become the only delete barrier, never reachable | ORM catalog (`models/subject.py`) | none (0 rows; additive model change only) | Certified Enrollment/Group rows can never be cascade-deleted via Subjects |
| **R-3** | `SubjectInUseException` defined but never raised; service delete has no in-use guard (PG IntegrityError → 500 risk) | Legacy delete assumed FK failure surfaced raw | **GUARD RATIFIED.** Deactivate = the soft-terminal action; guarded: **409 ConflictError** when the subject is referenced by any non-terminal Enrollment or any Group (live reference check, tenant-scoped). `SubjectInUseException` retired with the legacy surface; ConflictError 409 mapping per certified error map | Application (handler/command), API, Infrastructure (repo read) | none | Error map gains 409 deactivation-guard; parity with Finance payment-guarded cancel |
| **R-4** | Cross-BC asymmetry: Enrollment stores `subject_id` without runtime lookup; Group validates on create/update only; no rename/activation propagation | BCMP-002 (invariant) vs BCMP-003 (validated FK) divergence | **REFERENCE-ONLY ANCHOR CONTRACT RATIFIED.** `subjects.id` is identity-only for Enrollment and Group; no ownership duplication, no domain navigation (`Subject.groups/enrollments` cascade removal enforces). Frozen consumers keep the **frozen legacy `SubjectRepository`** as read-only (Finance precedent: frozen `EnrollmentRepository`); **zero imports changed in certified code — ADR-030/029 untouched**. Rename/deactivate do not propagate to consumers (stored id stable) | Domain (contract), Infrastructure (frozen reader retained) | none | No certified-BC regression; Group invariant-3 validation semantics unchanged |
| **R-5** | 0 rows; no backfill data | — | Additive `tenant_id` (backfill = `school_id` mirror, ADR-027) + `version` DEFAULT 1; no data exercise | Migration (alembic) | single head preserved | arithmetic exact at implementation |
| **R-6** | `is_active` dual-flag precedent risk (ADR-030 R-5) | boolean attribute with no enum | **RATIFIED AS STORED LEGACY-PARITY ATTRIBUTE** — no derived semantics, no invented status machine (Finance `contractstatus`/Assessment `assessmentstatus` precedent: enums only where production enums exist) | Domain VO | none | vocabulary frozen |
| **R-7** | super_admin has no subjects codes (9 codes only) | seeding lag (INFO-1 pattern) | Seed family extended to **super_admin + School Admin** (finance precedent) | Authorization (seed) | none | authorization coverage complete at cut-over |
| **R-8** | Dormant unratified `AcademicYear` entity in Enrollment domain | ADR-029-era partial | **RECORDED OUT OF SCOPE** — not Subjects, not this sprint | — | none | — |
| **R-9** | Identity legacy tables (`users/roles/user_roles/role_permissions/permissions`; `permissions` = 0 rows) | identity BC program owns them | **RECORDED OUT OF SCOPE** — ID program; no action | — | none | — |

---

## 3. Bounded Context

**Subjects BC** = the live `subjects` table only (single-writer: the ratified
Subjects stack writes `subjects`; nothing else does — verified: only
`SubjectService` (to be retired) ever wrote it, unmounted/unreachable).

**Not in context:** none invented. Subjects owns no FK outward (verified:
`subjects` has no outbound FK except `school_id → schools.id`). `students`,
`classes`, `academic_years` remain Option-D hardened legacy (separate future
approval). Refunds/GroupPriceSet remain DEFERRED v1.1 (ADR-035 C9/R-7).

---

## 4. Canonical Catalog

**Ratified aggregate — production table only, ownership explicit:**

- **`subject`** 1:1 ↔ `subjects` (13 columns verbatim):
  `id VARCHAR(36) PK` · `school_id VARCHAR(36) NOT NULL FK→schools` ·
  `code VARCHAR(20) NOT NULL` · `name VARCHAR(100) NOT NULL` ·
  `description TEXT NULL` · `display_order INTEGER NOT NULL` ·
  `color VARCHAR(20) NULL` · `icon VARCHAR(100) NULL` ·
  `is_active BOOLEAN NOT NULL` · `created_at/updated_at` NOT NULL ·
  `created_by/updated_by` NULL.
- Invariants (production): `UNIQUE(school_id, code)` (409),
  `UNIQUE(school_id, name)` (409) — live constraints, dual-enforced at
  application + DB (BCMP certified standard).
- Identity: `SubjectId` (StronglyTypedId, ADR-024), tenant-scoped by
  construction.

No invented entities, no invented tables, no duplicated ownership.

---

## 5. Lifecycle

Ratified production lifecycle **only** (`is_active` boolean, live column):

```
create ──► is_active=true ──► update (fields, uniqueness 409)
                 │
                 ├──► deactivate (is_active=false) — SOFT-TERMINAL equivalent of delete
                 │        guarded: 409 ConflictError when referenced by
                 │        any non-terminal Enrollment or any Group (live check)
                 │
                 └──► reactivate (is_active=true) — restore (legacy activate() parity)
```

- **Delete is REJECTED (R-1)** — documented replacement: deactivation.
- No `was_deleted` column (is_active IS the soft state; no schema redesign).
- `activate()`/`deactivate()` legacy methods map 1:1 to the ratified
  Activate/Deactivate domain operations.

---

## 6. Cross-BC Contracts

| Consumer (CERTIFIED) | Contract | Mechanism |
|---|---|---|
| **Enrollment (BCMP-002)** | `enrollments.subject_id` identity-anchor, NOT NULL, set at create, immutable | FK (NO ACTION); stored id; no runtime lookup (unchanged) |
| **Group (BCMP-003)** | `groups.subject_id` identity-anchor + **live existence validation** (ADR-030 §4 invariant 3) | FK (NO ACTION); validator keeps reading via **frozen legacy `SubjectRepository`** (read-only) — zero certified-code changes (Finance frozen-reader precedent) |

Subjects exercises **no** ownership over enrollments/groups; consumer reads are
reference-only. `models/subject.py` relationships to `Group`/`Enrollment` are
**not navigable in the ratified domain** (cascade removal R-2; ORM relationship
kept non-cascade for catalog parity only).

---

## 7. Events

Minimal v1 catalog — **4 events** (mapping the 4 legacy domain operations),
**tenant_id mandatory on every event, post-commit only**, published via the
certified `EventPublisher`/UnitOfWork:

| Event | Trigger | Fields (core) |
|---|---|---|
| `SubjectCreated` | create | tenant_id, subject_id, code, name, display metadata |
| `SubjectUpdated` | update (any field edit) | tenant_id, subject_id, changed fields |
| `SubjectDeactivated` | deactivate (guard passed) | tenant_id, subject_id |
| `SubjectActivated` | reactivate | tenant_id, subject_id |

Catalog-only today: **zero subscribers** (verified — no consumer subscribes to
subject events; enrollment/group are repo readers, not event listeners). No
fabricated events; no pre-install consumers.

---

## 8. Persistence

**Greenfield modernization of the live table — additive, non-destructive
(ADR-028 strangler; ADR-027 tenant strategy):**

- **`tenant_id`** VARCHAR(36) NOT NULL DEFAULT `''` — backfill = `school_id`
  (same values, 1:1 mirror); `ix_subjects_tenant_id` index.
- **`version`** INTEGER NOT NULL DEFAULT 1 — concurrency token mapped to
  `ConcurrencyToken` at the mapper; optimistic locking active from cut-over.
- **No new tables, no enums, no drops, no rename, no data rewrite** (0 rows).
- Single alembic head preserved (down_revision = `c9d4e5f6a7b8`).
- `models/subject.py` mirrors the additive columns (sqlite API-test schema
  parity — BCMP-002…008 catalog precedent); **cascade directives removed
  (R-2)**.

---

## 9. Repository (certified standards)

| Standard | Decision |
|---|---|
| Tenant-scoped | `_scoped(tenant_id)` filter on every query (school_id==tenant_id mirror) |
| Commit-free | handlers receive `UnitOfWork`; no `commit()` inside repos |
| ConflictError | optimistic-lock + uniqueness violations → `ConflictError` → 409 |
| Delete guard | **deactivate-guard**: live reference check (non-terminal enrollments / groups) → `ConflictError` 409 |
| Single-writer | Subjects stack is the only writer of `subjects`; frozen legacy repo is read-only consumption |
| Zero-Translation Mapper | `subject_mapper` maps DB row → aggregate verbatim (column names = domain fields; no enums to translate; `school_id`/`tenant_id` both written on every row) |

---

## 10. Authorization

Ratified codes:

- **`subjects.view`** — list, get (School Admin, super_admin)
- **`subjects.create`** — create (School Admin, super_admin)
- **`subjects.update`** — update/activate/deactivate (School Admin, super_admin)

**`subjects.delete` REMOVED (R-1)** — documented rationale: certified standard
has no delete permissions; terminal semantics served by guarded deactivation
(Finance `finance.*` precedent — no delete codes). De-scoping applied at
implementation (seed script family; live DB row superseded by the idempotent
seed re-run per BCMP-PC-001 seeding practice).

Ownership probes: cross-tenant access → 403 (ForbiddenHTTP, ID-008A pattern)
verified at implementation.

---

## 11. Vocabulary Freeze

Approved (production vocabulary only — live columns): `subject`, `code`, `name`,
`description`, `display_order`, `color`, `icon`, `is_active`, `school_id` /
`tenant_id`, `version`.

**Rejected / unsupported terminology** (0 production artifacts — never created,
never ratifiable): course, curriculum, subject-category, discipline, material,
module, subject-type — none exist in live PG; nothing invented.

---

## 12. ACL Decision

**D1 — NO ACL.** Evidence: the legacy `is_active` boolean + uniqueness
constraints carry **no semantic divergence** — mapper is zero-translation
(column = domain field); no fabricated vocabulary; no state-machine
reconciliation needed (Finance/Assessment/Admission D1 precedent). An
Anti-Corruption Layer would add translation without a semantic gap to bridge.

---

## 13. Retirement (legacy Subjects surface — strangler)

| Artifact | 2026-08-05 state | Decision |
|---|---|---|
| `app/api/v1/subjects.py` (5 endpoints, unmounted) | dead (0 importers; OpenAPI 0 paths) | **RETIRED** — replaced by the ratified router (mounted) |
| `app/services/subject_service.py` (~185 LOC) | dead (imported only by the unmounted router) | **RETIRED** |
| `app/schemas/subject.py` (~49 LOC) | dead (router/service only) | **RETIRED** |
| `app/exceptions/subjects.py` (~33 LOC; `SubjectInUseException` never raised) | imported by retained legacy `group_service.py` (dead as a unit, kept frozen per BCMP-003) | **RETIRED from Subjects usage; file retained FROZEN** as part of the frozen legacy read surface (Finance precedent: frozen readers kept) |
| `app/repositories/subject_repository.py` (~87 LOC) | **LIVE READER** — Group BC validator (ADR-030 invariant 3) | **RETAINED FROZEN** (read-only) — zero certified-Code changes; Subjects stack uses its ratified repo |
| `app/models/subject.py` (~158 LOC) | catalog on `Base.metadata`; imported by group tests | **KEPT AS CATALOG** — additive `tenant_id`/`version`; **cascades removed (R-2)** |
| `app/domains/…` | **none exist** (verified) | nothing to retire; greenfield domain |
| tests | **0 subjects tests exist** (verified) | retire 0; new tests authored at implementation |

---

## 14. Baseline (live, 2026-08-05 — measured in this sprint)

| Metric | Current | After BCMP-009 (expectation, exact N measured at implementation) |
|---|---|---|
| pytest | **2,020 passed / 0 failed** | **2,020 − 0 + N + 1** (N = new subject tests ≥ 8; +1 = `read_repository` contract row `("subject", SubjectRepository, Subject, SubjectId)`, ADR-034 §14 precedent) |
| mypy | 540 files | ≈ 540 + new stack files |
| ruff | app clean; tests = frozen 11-site baseline | identical discipline |
| OpenAPI | 83 paths / 113 methods | **84 paths / 117 methods** (list/get/create/update; delete removed — net +1 path, +4 methods) |
| Alembic | single head `c9d4e5f6a7b8` | single head `c9d4e5f6a7b8` → new additive head |
| ADRs | 11 APPROVED (025–035) | **12 APPROVED (025–036)** |

---

## 15. Roadmap

```
BCMP-009 (implementation) ─► BCMP-009R (review) ─► BCMP-009A (corrective, if needed)
      ─► BCMP-009AR (focused review) ─► Stage-7 Commit ─► BCMP-010 (next Discovery:
      remaining Option-D surfaces (students/classes/academic_years) or R-7
      adjacent work per ADR-028/ADR-030 §2 — decided at BCMP-010 Phase 0)
```

---

## 16. Quality Compliance

- Migration roundtrip (upgrade→downgrade→re-upgrade) on throwaway PG at
  implementation; dev DB untouched until BCMP-009 implementation.
- API suite on sqlite (`Base.metadata.create_all` catalog parity) + live-PG
  smoke via real app classes (BCMP-008 precedent).
- Error map: 404 (missing/cross-tenant subject), 409 (uniqueness, deactivate
  guard, optimistic lock), 422 (schema extra-forbid), 400 (validation),
  403 (ownership probe).
- All gates identical discipline: pytest/ruff/mypy/compileall/configure_mappers/
  OpenAPI/alembic current==head.

---

## 17. Success Criteria

| Criterion | State |
|---|---|
| Governance only (no code/migrations/schema/commits) | ✓ this ADR |
| Every Discovery finding resolved (R-1…R-9) | ✓ §2 matrix |
| Canonical catalog = live table verbatim | ✓ §4 |
| Ownership: Subjects owns Subject; everything else reference-only | ✓ §3/§6 |
| Tenant-by-construction, additive migration | ✓ §8 |
| Lifecycle = production only; delete rejected w/ replacement | ✓ §5/R-1 |
| Minimal v1 events, tenant_id mandatory, post-commit | ✓ §7 |
| Repos certified standard; NO ACL with evidence | ✓ §9/§12 |
| Retirement plan explicit | ✓ §13 |
| Baseline + roadmap arithmetic | ✓ §14/§15 |

---

## Final Status

**ADR-036 — APPROVED → FROZEN.** Resolves every BCMP-009 Discovery finding
(R-1 delete rejected → guarded deactivation, R-2 cascades removed, R-3
deactivate-guard 409, R-4 reference-only anchor + frozen reader, R-5 additive
columns, R-6 is_active legacy-parity, R-7 seed family extended, R-8/R-9
recorded out of scope). Ratifies **Subjects BC** — canonical catalog = the live
`subjects` table verbatim; single-writer; identity-anchor contract with
Enrollment (BCMP-002) and Group (BCMP-003); 4-event catalog (tenant_id,
post-commit); additive migration (tenant_id + version + index, single head);
certified repo standards + zero-translation mapper; authorization
`subjects.view/create/update` (**delete removed**); D1 — NO ACL; 683-LOC legacy
retirement plan with frozen readers preserved; baseline 2,020/0 → 2,020+N+1,
OpenAPI 83→84 paths.

**Governance only — zero code, zero schema, zero commits. BCMP-009
UNBLOCKED — ready for implementation.**