# BCMP-002AR — Corrective Independent Certification Review (Enrollment)

| | |
|---|---|
| **Program** | Business Context Modernization |
| **Sprint under review** | BCMP-002A — Certification findings resolution (corrective) |
| **Review type** | Focused Independent Review — **READ ONLY** |
| **Architecture baseline** | LOCKED |
| **Prerequisites** | BCMP-002 · BCMP-002R · BCMP-002A · ADR-029 |
| **Method** | Live repository evidence only. BCMP-002A's implementation report was **not trusted** — every closure re-verified from source and re-executed gates. |
| **Repository** | `C:\Users\abdos\OneDrive\Desktop\EduNova\edunova-erp` @ working tree (as-is) |
| **Date** | 2026-08-02 |

---

## 1. Executive Summary

**DECISION: ✅ PASS**

All six BCMP-002R findings are **closed** with live source verification. No new findings.

| Closure | Verified from source | Outcome |
|---|---|---|
| **F-1** | `enrollment_paused.py` / `enrollment_resumed.py` declare `tenant_id: str`; `entities/enrollment.py` `pause()`/`resume()` populate `tenant_id=self.tenant_id`; payload = enrollment_id + student_id + tenant_id + group_id + level_code (ADR-029 §7.3 exact) | ✅ CLOSED |
| **F-2** | `Enrollment.create`/`repository.add` exist **only** in `CreateEnrollmentHandler` (lines 87/101); Promote/Transfer/Fail handlers are get → domain transition → update → commit → publish(1) → return terminal DTO; router creates enrollments only via `POST /enrollments` → `CreateEnrollmentHandler` — no hidden runtime path | ✅ CLOSED |
| **F-3** | `remove()` = unscoped refusal + `_scoped(delete …)`; `update()` = unscoped refusal + `_scoped` + version guard; repository contains **zero** commit/rollback calls | ✅ CLOSED |
| **F-4** | `list_assignments()` filters `assignment_table.c.tenant_id == self._tenant_id` when bound (query + tests) | ✅ CLOSED |
| **F-5** | `events/__init__.py` imports + `__all__` = 12/12 events incl. `GroupChanged` | ✅ CLOSED |
| **F-6** | Corrected counts match live (BCMP-002 delivered: extension 32 / app-ext 10 / parity 17 / API 26; BCMP-002A added +1/+3/+3 = 7 → live 33/13/17/26, total 2,496); table docstring states name-token vocabulary; no stale "re-enroll" terminology in impl report | ✅ CLOSED |

**Gates re-executed this review:** 2,496 passed · ruff clean · mypy 695 · compileall OK · configure_mappers OK · alembic single head + dev current `d3e8b5f1a902` · OpenAPI 60 paths (unchanged — corrective scope held).

---

## 2. Finding Closure Matrix

| BCMP-002R finding | Fix (BCMP-002A claim) | Live verification (this review) | Verdict |
|---|---|---|---|
| **F-1** MED — events omit `tenant_id` (ADR-029 §7.3) | `tenant_id: str` added to both events; aggregate populates from `self.tenant_id` | Source-read both event dataclasses (field present, frozen, kw_only) and both event factories in `entities/enrollment.py` (`tenant_id=self.tenant_id`, lines 199/221); docstrings cite §7.3. Test assertions: `test_enrollment_extension.py` pause/resume tests assert `events[0].tenant_id == "tenant-1"` | ✅ CLOSED |
| **F-2** MED — unratified auto re-enrollment in Promote/Transfer/Fail (+ stale `level_id` on promote re-enroll) | Behavior removed; handlers terminal-only | grep `Enrollment.create`/`repository.add` across `handlers.py` → **only CreateEnrollmentHandler** (lines 87/101). Full source trace of the three handlers: `get_by_id → domain method → update → commit → publish_many → return terminal DTO`. No `add` in any terminal handler; router has no other creation path. Proof tests assert `repo.list_all() == 1` and exactly 1 published event with ratified payload | ✅ CLOSED |
| **F-3** MED — `remove()` unscoped DELETE; `update()` unscoped-able | `remove()` wrapped in `_scoped`; `update()` refuses unscoped | Source: `remove()` raises `ValueError` w/o tenant and executes `self._scoped(delete(enrollment_table).where(id==…))`; `update()` raises `ValueError("update() requires a tenant_id")` before version-guarded scoped UPDATE; grep count of `commit`/`rollback` in file = 0 (commit-free preserved) | ✅ CLOSED |
| **F-4** LOW — `list_assignments()` unscoped | tenant filter added | Source: `query.where(assignment_table.c.tenant_id == self._tenant_id)` when bound, before `order_by(assigned_at)`; regression test asserts tenant-2 sees `[]` | ✅ CLOSED |
| **F-5** LOW — `GroupChanged` missing from package exports | exported | Source-read `events/__init__.py`: 12 imports, 12-entry `__all__` incl. `GroupChanged`; package test asserts exact set equality + `getattr` resolution | ✅ CLOSED |
| **F-6** LOW — doc inaccuracies (counts 26/15, "lowercase" vocabulary, "re-enroll" wording) | corrected | Live `--collect-only`: extension 33 (32 + 1 new), app-ext 13 (10 + 3 new), parity 17, API 26 — matches BCMP-002 delivered (32/10/17/26) + BCMP-002A additions (+1/+3/+3); impl report §1/§4/§5/§11 corrections verified; `enrollment_table.py` docstring now states enum NAME tokens | ✅ CLOSED |

**New findings: none.** One INFO observation (Obs-1, non-finding): the assignment-record UPDATE inside `update()` filters by assignment id only (no tenant predicate) — unreachable cross-tenant because the parent enrollment read is tenant-scoped and version-guarded first; not part of any BCMP-002R finding; recorded for future hardening only.

## 3. Evidence Matrix (live verification log)

| # | Claim | Verification performed | Outcome |
|---|---|---|---|
| E-1 | 2,496 tests pass | `pytest tests/ -q` (executed) | ✅ 2,496 passed, 0 failed |
| E-2 | ruff clean (app + enrollment suites) | `ruff check app/ tests/domains/enrollment tests/application/enrollment tests/infrastructure/enrollment tests/api/business/test_enrollments_api.py` | ✅ All checks passed |
| E-3 | mypy clean, 695 files | `mypy app/` | ✅ Success, 695 source files |
| E-4 | compileall OK | `compileall -q app/` | ✅ OK |
| E-5 | configure_mappers OK | `configure_mappers()` | ✅ OK |
| E-6 | Single alembic head; dev at head | `alembic heads` + `alembic current` | ✅ head == current == `d3e8b5f1a902` (no schema change in corrective sprint) |
| E-7 | OpenAPI unchanged (60 paths) | `app.openapi()` live | ✅ 60 paths — corrective scope held |
| E-8 | Events carry tenant_id | source read + test assertions | ✅ F-1 |
| E-9 | Only one enrollment-creation path remains | grep `Enrollment.create`/`.add(` in handlers (lines 87/101 only) + router (line 252 only) | ✅ F-2 |
| E-10 | Terminal handlers emit exactly 1 event, create no rows | source trace + `TestTerminalHandlersNoReEnrollment` (3 tests) | ✅ F-2 |
| E-11 | remove/update tenant-guarded; commit-free | source read; grep `commit\|rollback` = 0 | ✅ F-3 |
| E-12 | list_assignments tenant-filtered | source read + `test_list_assignments_is_tenant_scoped` | ✅ F-4 |
| E-13 | 12/12 events exported | source read `events/__init__.py` + `TestEventPackageExports` | ✅ F-5 |
| E-14 | Report counts/terminology accurate | live `--collect-only` (33/13/17/26); impl-report corrected lines; table docstring | ✅ F-6 |
| E-15 | BCMP-002A added exactly 7 tests | 2,496 − 2,489 = 7 = (+1 extension, +3 app-ext, +3 repo) | ✅ consistent |

## 4. Regression Summary

- **2,496 passed** (2,489 prior + 7 new proof tests), **zero failures** — full suite re-run this review.
- All previous enrollment suites green (domain 33+ · application 13+ existing · infrastructure parity 17 + repository suite incl. new scoping tests · API 26).
- No behavioral regression introduced: only terminal-handler expectations updated (previously asserted the removed re-enrollment), all other suites untouched by the corrective sprint.

## 5. Quality Gates

| Gate | Command | Outcome |
|---|---|---|
| Regression | `pytest tests/ -q` | ✅ 2,496 passed, 0 failed |
| Lint | `ruff check app/` + enrollment suites | ✅ clean |
| Types | `mypy app/` | ✅ Success (695 files) |
| Bytecode | `compileall -q app/` | ✅ OK |
| Mappers | `configure_mappers()` | ✅ OK |
| Migrations | `alembic heads` / `current` | ✅ single head `d3e8b5f1a902` (heads == current, dev PG) |
| API inventory | `app.openapi()['paths']` | ✅ 60 paths (unchanged) |

## 6. Final Decision

**PASS** ✅ — every BCMP-002R finding is closed with live-verified evidence; no new findings; gates re-executed green.

- F-1 … F-6 all **CLOSED** (source-verified, not report-trusted).
- ADR-029 compliance restored: new events carry the §7.3 payloads; Promote/Transfer/Fail are terminal-only per §7.2; no unratified semantics remain.
- ADR-028 §9 compliance restored: `remove()`/`update()`/`list_assignments()` tenant-guarded; repository commit-free.
- Corrective scope discipline verified: no migration, no API-surface change (60 paths), no new features.

**Final status: BCMP-002AR — CERTIFIED. Enrollment Corrective Review COMPLETE.** Certification of the Enrollment BC (BCMP-002 + BCMP-002A) is restored per OGR-001.

---

*Review performed 2026-08-02. Read-only — the only file created is this report; no code, schema, migration, documentation, or commit was modified.*
