# BCMP-009R — Independent Certification Review: Subjects Domain Modernization

| | |
|---|---|
| **Program** | Business Context Modernization Program (BCMP-PC-001 baseline) |
| **Sprint** | BCMP-009 — Business Context: **Subjects** |
| **Stage** | Independent Certification Review |
| **Mode** | **READ ONLY** — no fixes, no commits, no implementation |
| **Architecture** | ADR-036 (APPROVED → FROZEN) |
| **Branch** | `chore/tech-003-repository-hygiene`; HEAD `85cc9cb` (docs-bcmp-008) |
| **Artifact under review** | `verification/BCMP-009_IMPLEMENTATION_REPORT.md` + working tree |
| **Verdict** | **PASS** — 0 findings (4 INFO) → recommend **Stage-7 Commit**, then **BCMP-010 Discovery** |

---

## 1. Executive Summary

BCMP-009R re-verified the Subjects BC implementation **from live evidence only**
(the implementation report was treated as claims, never as proof). Every claim
was re-executed: repository state (git), runtime wiring (code + live OpenAPI +
runtime smoke), ADR-036 section-by-section (frozen text vs live code), the
additive migration (live dev PG + a **throwaway PG database** upgrade →
backfill → downgrade → re-upgrade cycle), the repository standards (code read +
full test suites + **live PG smoke through the real application classes**),
authorization (live permission rows + API suite), the OpenAPI arithmetic
(reconciled live), and all eight quality gates (independently re-run).

**Result: zero findings.** The implementation matches ADR-036 exactly — no
reinterpretation, no invented vocabulary, no deviation with any impact. Four
INFO items are recorded (dev-DB seed lag; ADR-036 §14 OpenAPI estimate vs
runtime; the "+1" contract-row arithmetic; audit-column precedent), all
precedent-consistent and already documented in the implementation records.

---

## 2. Evidence inventory (all live, all re-executed in this review)

| # | Evidence | Where observed |
|---|---|---|
| E-1 | HEAD `85cc9cb`; working tree = 9 tracked changes + 13 untracked paths (no temp/throwaway artifacts; graphify-out/ excluded) | `git log/status` |
| E-2 | Legacy router authored at `c5cf391`; `main.py` at HEAD had **no** subjects include (grep exit 1) — "never mounted" claim **confirmed** | `git log/show HEAD:main.py` |
| E-3 | `subject_service.py` existed at HEAD (179 LOC) and is now deleted (D); 0 importers in `app/`+`tests/` | `git status`, grep |
| E-4 | Legacy `app/repositories/subject_repository.py` importers = ONLY `groups.py`, `group/handlers.py`, `group_service.py`, `test_group_application.py` (Group-BC invariant-3 reader) — frozen-reader claim **confirmed** | grep |
| E-5 | `app/exceptions/subjects.py` importer = ONLY `group_service.py` | grep |
| E-6 | New subject stack (`domains/`, `application/`, `infrastructure/persistence/subject/`, router, schemas) imports **zero** legacy modules (`app.repositories`, `app.exceptions`, `app.services`, `app.api.v1`) | grep |
| E-7 | Subjects-table writers = ONLY `subject_repository.py` (repo) + `subject_tables.py` (shape) — **single writer confirmed** | grep |
| E-8 | 4 subject events imported only by domain internals + the application handler — **zero subscribers confirmed** (catalog-only) | grep |
| E-9 | Vocabulary freeze: `course/curriculum/subject-category/discipline/material/module/subject-type` appear in the new stack **only in docstrings stating rejection**; `subjects.delete`/DELETE absent from router (405 not routed) | grep |
| E-10 | Live OpenAPI: **85 paths / 117 methods**; `/subjects` = {GET, POST}, `/subjects/{subject_id}` = {GET, PUT} — exactly 4 verbs; finance 8 paths; 0 `/billing` | `app.openapi()` |
| E-11 | alembic: **single head `d7a1b2c3e4f5`**; dev current == head; chain `… c9d4e5f6a7b8 → d7a1b2c3e4f5` linear | `alembic heads/current/history` |
| E-12 | Dev PG: `tenant_id` VARCHAR(36) NOT NULL default `''`, `version` INT NOT NULL default 1; indexes pkey/school_id/tenant_id; constraints pkey + school FK + 2 uniques preserved; `subjects`/`enrollments`/`groups` = **0 rows** | psql information_schema/pg_indexes/pg_constraint |
| E-13 | Migration roundtrip on throwaway PG `edunova_009r`: 10-step chain to `c9d4e5f6a7b8` → legacy-shape subject row seeded → upgrade head: **backfill tenant_id == school_id, version=1, index created** → downgrade `c9d4e5f6a7b8`: **columns+index dropped, row data intact** → re-upgrade: backfill re-applied; DB dropped after | psql + alembic transcripts |
| E-14 | PG smoke via real classes (Create/Get/Update/Deactivate/Reactivate handlers + `SqlAlchemySubjectRepository` + `SessionUnitOfWork`): CREATE active ✓ READ ✓ UPDATE ✓ legacy-row read (version=1, tenant backfilled) ✓ DEACTIVATE ✓ REACTIVATE unrestrained ✓ **GUARD** (group ref → `count_references=1` → CONFLICT; subject stayed active — no half-apply) ✓ **STALE VERSION** → ConflictError ✓ **TENANT ISOLATION** (other-tenant get → None, list → []) ✓ **CLEANUP** (smoke row removed) ✓ | transcript |
| E-15 | Runtime smoke: uvicorn boot → `/openapi.json` 200, `/docs` 200, `/subjects` unauthenticated **401** `{"code":"UNAUTHORIZED",…}` | curl |
| E-16 | Live permission rows (dev PG): School Admin still carries the legacy 4-code family **incl. `subjects.delete`** — INFO-1 (seed deferred) confirmed | psql identity_role_permissions |
| E-17 | Full suite re-run: **2,097 passed / 0 failed** (293 warnings); ruff app/scripts clean; ruff tests = 11-site frozen baseline; mypy **559 files**; compileall exit 0; configure_mappers OK | gate runs |
| E-18 | Baseline 2,020 anchored in committed records (`2f55015` implementation report + `85cc9cb` PROJECT_STATUS) | `git show` |

---

## 3. Runtime wiring (mission item 1) — verified end-to-end

```
GET/POST /subjects, GET/PUT /subjects/{id}
  → Depends(require_permission("subjects.view|create|update"))   [E-10/E-17: 401/403 tests]
  → Depends(get_current_tenant)  (ambient tenant; no client tenant input)  [code read]
  → handler (Create/Update/List/GetSubjectById)                   [code read]
      → SqlAlchemySubjectRepository(db, tenant_id)  (scoped, commit-free) [code read]
      → SessionUnitOfWork(db).commit() → InMemoryEventPublisher.publish_many() (post-commit) [code read]
      → Subject aggregate (create/update/deactivate/activate; version increments) [code read + E-14]
```

- **Single writer** — E-7: no other module writes `subjects`.
- **Zero legacy imports** — E-6.
- **Frozen readers only** — E-4/E-5: legacy repo + exceptions retained exclusively for the Group BC surface; the new stack never touches them.
- Ownership probes: GET/PUT `/{id}` run `_probe_subject_owned` → cross-tenant **403** (ForbiddenHTTP, ID-008A), missing → **404** (E-17: `test_cross_tenant_get_is_forbidden`, `test_cross_tenant_update_is_forbidden`, `test_get_missing_is_not_found`).
- Error map verified by tests: 401/403/404/409 (uniqueness + guard + stale)/422 (extra field)/405 (DELETE not routed)/400 (VALIDATION branch present).

## 4. ADR-036 section-by-section (mission item 2)

| ADR-036 § | Ratified decision | Live verification |
|---|---|---|
| §1 Context | subjects = only unmapped surface with router-ready seeded family; never mounted | E-2/E-16 |
| §2 R-1 | DELETE rejected; guarded deactivation; `subjects.delete` de-scoped | E-9/E-10/E-16/E-17 (405; seed script diff removes code; dev row superseded — INFO-1) |
| §2 R-2 | ORM cascades removed | model diff: `cascade="all, delete-orphan"` removed from both relationships (back_populates intact) |
| §2 R-3 | Deactivate-guard 409 (non-terminal enrollments + any group) | handler code + `count_references` probe + tests (enrollment/group/terminal-doesn't-block/other-tenant-don't-count) + **E-14 PG guard** |
| §2 R-4 | Reference-only anchor; frozen legacy reader | E-4/E-5/E-6; zero certified-code changes (groups/enrollments untouched — git diff shows no enrollment/group source edits) |
| §2 R-5 | Additive tenant_id+version+index, backfill=school_id | E-11/E-12/E-13 |
| §2 R-6 | is_active legacy-parity boolean, no status machine | aggregate + core table (Boolean column; no enum) |
| §2 R-7 | Seed family super_admin + School Admin | seed diff (3 codes added to super_admin; delete removed from School Admin); live DB deferred — INFO-1 |
| §2 R-8/R-9 | Out of scope | no AcademicYear/identity changes in diff |
| §3 Bounded context | Subjects owns subjects only; no outbound FK besides schools | E-7; core table has no FK defs (PG FKs untouched) |
| §4 Catalog | 13 columns verbatim + invariants | core table 15 columns = 13 legacy + 2 additive; PG unique constraints present (E-12) |
| §5 Lifecycle | create→active; deactivate soft-terminal guarded; reactivate unrestrained | entity code + tests + **E-14** (reactivate after failed deactivate) |
| §6 Cross-BC | Group validator keeps reading via frozen legacy repo | E-4 (groups.py/group/handlers.py import legacy repo) |
| §7 Events | 4 events, tenant_id mandatory, post-commit, catalog-only | E-8; handler publishes after `uow.commit()` |
| §8 Persistence | additive, single head, model mirrors columns, cascades removed | E-11/E-12/E-13; model diff |
| §9 Repo standards | scoped / commit-free / ConflictError / delete guard / single-writer / zero-translation | code read + tests + E-14; mapper writes both school_id and tenant_id (verified on PG: row school_id==tenant_id) |
| §10 Authorization | 3 codes; delete removed; ownership 403 | E-10/E-16/E-17 |
| §11 Vocabulary freeze | ratified vocabulary only | E-9 |
| §12 D1 — NO ACL | zero-translation; no semantic divergence | mapper is column↔field verbatim; no ACL artifact exists |
| §13 Retirement | router/service/schemas retired; frozen readers + catalog model kept | E-2/E-3/E-4/E-5; model M (additive) |
| §14 Baseline | 2,020 → 2,020+N+1; OpenAPI 83→84 (est.) | **2,097 = 2,020+77** (E-17/E-18); OpenAPI runtime **85** — INFO-2/INFO-3 |
| §15 Roadmap | 009R → 009A-if-needed → 009AR → Stage-7 → 010 | this review; verdict PASS (no 009A) |
| §16 Quality | identical discipline | E-17 |
| §17 Success criteria | all ✓ | matrix above |

## 5. Migration (mission item 3) — verified on live dev PG + throwaway PG

- Single head `d7a1b2c3e4f5`, `down_revision = c9d4e5f6a7b8`, linear chain (E-11).
- Dev PG current == head; additive columns + `ix_subjects_tenant_id` present; **all legacy constraints preserved** (pkey, `subjects_school_id_fkey`, `uq_subject_code_per_school`, `uq_subject_name_per_school`); 0 rows (E-12).
- **Roundtrip (throwaway `edunova_009r`, dropped after)**: upgrade `c9d4e5f6a7b8` (10-step chain) → seed legacy-shape school+subject rows → `upgrade head` → **backfill `tenant_id = school_id`, `version = 1`, index created** → `downgrade c9d4e5f6a7b8` → **both columns + index dropped, subject row intact** → `upgrade head` → **backfill re-applied** (E-13).
- Backfill is a pure mirror (ADR-027): no data transformation beyond `tenant_id = school_id`.

## 6. Repository standards (mission item 4)

| Standard | Evidence |
|---|---|
| Tenant-scoped | `_scoped()` on every query; **unscoped writes raise ValueError** (tested); E-14 isolation |
| Commit-free | no commit in repo; `SessionUnitOfWork` at handler (code read) |
| ConflictError | stale UPDATE (`WHERE version = base`) → ConflictError (tested + **E-14 PG**) |
| Deactivate guard | `count_references` raw COUNT over non-terminal enrollments (`status NOT IN terminal_statuses()`) + ANY group, tenant-scoped; guard in handler → CONFLICT (tested at 3 layers + **E-14 PG**: group ref counted=1, deactivate rejected, subject stayed active) |
| Zero-translation mapper | `row_to_subject`/`subject_to_row` verbatim; **both** `school_id` + `tenant_id` written from aggregate tenant (verified on PG row) |

## 7. Live PostgreSQL smoke (mission item 5) — full transcript green

Insert (created active, events published) → Read → Update (name/order) → legacy backfilled row read (version=1) → Deactivate → Reactivate (unrestrained) → **Guard conflict** (group reference → CONFLICT; no half-apply) → **Stale-version ConflictError** → **Tenant isolation** (foreign-tenant get/list empty) → **Cleanup** (0 residue beyond the seeded row). All through the real `app.application` + `app.infrastructure` classes. (E-14)

## 8. Authorization (mission item 6)

- Live dev PG: School Admin family = 4 codes incl. `subjects.delete` (pre-seed state — INFO-1); seed script diff removes the code and adds the 3 ratified codes to super_admin (E-16).
- API suite (sqlite, full app wiring): 401 unauthenticated; 403 no-permission on list/create/update; **405 DELETE (not routed)**; ownership probes 403 cross-tenant / 404 missing; 409 uniqueness ×2 + guard ×2 (enrollment, group); 422 extra field + missing code; terminal enrollment does NOT block deactivate; reactivation works (E-17).

## 9. OpenAPI (mission item 7) — verified live with reconciliation

- **Runtime: 85 paths / 117 methods** (E-10). Subjects family = exactly 4 operations over 2 unique paths.
- ADR-036 §14 estimated **84 paths** (net +1). Reconciliation (implementation report §10, independently confirmed): baseline 83 paths / 113 methods; `+2` unique paths (`/subjects` GET+POST, `/subjects/{subject_id}` GET+PUT) and `+4` methods → **85 / 117**. The estimate's "+1" collapsed the two new unique paths into one; no delete ever existed in the schema (405 route is not an OpenAPI operation — verified: schema lists only the 4 ratified verbs). The frozen ADR keeps its estimate; `ADR_INDEX.md` carries the appended correction note; report §10 documents the arithmetic. → **INFO-2**.

## 10. Quality gates (mission item 8) — independently re-run

| Gate | Result | vs implementation claim |
|---|---|---|
| pytest | **2,097 passed / 0 failed** (293 warnings) | identical |
| ruff app + scripts | clean | identical |
| ruff tests | 11-site frozen baseline (pre-existing; 0 new) | identical |
| mypy | 559 files, 0 errors | identical |
| compileall | exit 0 | identical |
| configure_mappers | OK | identical |
| OpenAPI | 85 paths / 117 methods | identical |
| alembic | single head `d7a1b2c3e4f5`, current == head (dev) | identical |

Test-count decomposition re-derived: +77 = 62 explicit (8 domain + 17 application + 14 infra + 23 API) + **4** read_repository contract tests (1 contract × 4 parametrized; file now 85) + **11** framework-independence walk rows (11 new domain files; file now 311). Baseline 2,020 anchored at E-18. Exact.

## 11. INFO items (no findings)

**INFO-1 — dev-DB permission seed lag (documented, precedent-consistent).**
Evidence: live `identity_role_permissions` still shows School Admin ×4 (incl. `subjects.delete`) and super_admin without subject codes (E-16); the seed script is updated (E-9). Impact: none at runtime — the ratified router gates on `subjects.view/create/update`; a user exercising the old `subjects.delete` code has no DELETE route to hit (405). Severity: INFO (BCMP-008 INFO-1 precedent, accepted through 008AR). Recommendation: run the idempotent seed at Stage-7/deployment per BCMP-PC-001 practice; record the row supersession in PROJECT_STATUS.

**INFO-2 — ADR-036 §14 OpenAPI estimate (84) vs runtime (85).**
Evidence: E-10 vs ADR-036 §14. Impact: documentation-only; the estimate-vs-runtime difference is fully reconciled (report §10 + ADR_INDEX note; §9 above). Severity: INFO (BCMP-007A "76 vs 75" precedent). Recommendation: accept as documented; optionally append the note to the ADR-036 file at 009A only if a future corrective touches the file — not required for certification.

**INFO-3 — ADR-036 §14 "+1" contract-row arithmetic.**
The formula "2,020 − 0 + N + 1" counts the `read_repository` contract row as one; empirically each row = 4 parametrized tests (+4), and the framework walk adds +11. Final: 2,020 + 62 + 4 + 11 = 2,097 (exact, E-17). Severity: INFO (BCMP-007 "−1"→−4 precedent). Recommendation: none.

**INFO-4 — audit columns (`created_by`/`updated_by`) written as NULL.**
The subjects table has nullable legacy audit columns; the mapper writes `created_by=None, updated_by=None` on every write. Evidence: `subject_mapper.py` vs the certified Group mapper (`group_mapper.py` writes `group.created_by` — which Group's ratified create path leaves None, as `Group.create()` takes no actor param). Impact: none — precedent-consistent (Group BC certified with the same semantics); columns are nullable and the dead legacy stack never populated them (0 rows). Severity: INFO. Recommendation: if ambient-actor stamping is ever ratified, it belongs to a future cross-cutting ADR (identity program), not this BC.

## 12. Findings

**None.** Every implementation claim was re-verified from live evidence (E-1…E-18); zero CRITICAL/HIGH/MEDIUM/LOW findings. The implementation is ADR-036-exact: single writer, frozen readers only, zero legacy imports in the new stack, additive single-head migration with verified backfill/downgrade, guarded deactivation replacing delete (405), 4-event catalog-only catalog, certified repo standards, ratified 3-code permission family, and the full error map.

## 13. Verdict

# ✅ **PASS** (0 findings; 4 INFO, all documented)

**Recommendation:**
1. **Stage-7 Commit** — two-commit precedent: `feat(bcmp-009)` (implementation + discovery + ADR-036 + reports + certification records; exclude `graphify-out/` + temp artifacts) then `docs(bcmp-009): record stage-7 commit hash (<hash>) in certification row`.
2. **BCMP-010 Phase 0 Discovery** — next context per ADR-028 (remaining Option-D surfaces `students`/`classes`/`academic_years`, or R-7 adjacent work per ADR-030 §2; ADR-035 deferred refunds v1.1 / GroupPriceSet remain queued).
3. **INFO-1** seed run at deployment (per BCMP-PC-001 seeding practice).

---

*Review executed READ ONLY — no fixes, no commits, no implementation, no dev-DB mutation. Throwaway database `edunova_009r` created, exercised, and dropped; dev `edunova` verified untouched (alembic `d7a1b2c3e4f5`, 0 rows). Working tree identical before and after the review (git status unchanged).*
