# Lint Baseline — EduNova ERP backend

**Document:** Lint baseline reference

**Program:** EduNova ERP

**Version:** 1.0

**Status:** APPROVED (RELEASE HARDENING PHASE 2 — P6)

**Applies To:** `backend/` (ruff config: `backend/ruff.toml`)

---

# Purpose

Records the **certified lint baseline** and every pre-existing finding so
the canonical branch's CI gates can be read against known numbers. This
document does NOT authorize fixing baseline findings; it makes the baseline
explicit (release-hygiene documentation only).

Certified toolchain (the venv used for the Phase 1/2 certification runs):

- ruff **0.15.22** (requirements.txt pins `ruff==0.16.1`; see §3 drift note)
- mypy 2.3.0 · pytest 9.1.1

---

# 1. Certified clean scopes (ruff check)

| Scope | Result | Notes |
|---|---|---|
| `ruff check app/` | **0 findings** | certified clean (Phase 1 + Phase 2 rerun) |
| `ruff check scripts/` | **0 findings** | includes `seed_identity_roles.py` (convergence changes are lint-clean) |
| `ruff format --check` on Phase-2 changed files | **clean** | `scripts/seed_identity_roles.py`, `tests/infrastructure/identity/test_seed_identity_roles.py` |

# 2. Pre-existing findings in tests/ (baseline — 21, NOT fixed)

`ruff check tests/` — statistics: 9× F401, 7× E741, 2× E402, 2× F811,
1× E711. Full list (snapshot at Phase 2):

```
tests/api/business/test_attendance_api.py:77:1   E402 module-import-not-at-top-of-file
tests/api/business/test_lessons_api.py:260:26   E741 ambiguous-variable-name `l`
tests/api/business/test_lessons_api.py:414:40   E741 ambiguous-variable-name `l`
tests/api/business/test_lessons_api.py:415:40   E741 ambiguous-variable-name `l`
tests/api/business/test_levels_api.py:206:31   E741 ambiguous-variable-name `l`
tests/api/business/test_levels_api.py:335:31   E741 ambiguous-variable-name `l`
tests/api/business/test_levels_api.py:336:31   E741 ambiguous-variable-name `l`
tests/api/business/test_programs_api.py:77:1   E402 module-import-not-at-top-of-file
tests/api/business/test_programs_api.py:310:5  F811 redefinition of unused `_switch`
tests/application/academic_year/test_academic_year_application.py:21:8  F401 unused `pytest`
tests/domains/shared/test_concurrency_token.py:133:25  E711 comparison to None
tests/infrastructure/identity/test_authentication_service.py:
   6:48, 7:59, 8:64, 9:43, 12:5, 13:5, 14:5, 17:5   F401 unused imports
   70:51                                          F811 redefinition of unused `AuditInfo`
tests/infrastructure/program/test_program_repository.py:254:34  E741 ambiguous-variable-name `l`
```

These are pre-existing (absent from the certification gate scope) and are
documented here as the tests/ baseline. The new Phase-2 convergence tests
(`tests/infrastructure/identity/test_seed_identity_roles.py`) are lint-clean
and add 0 findings.

# 3. Toolchain drift (documented limitation — NOT remediated in Phase 2)

- **Format drift:** `ruff format --check app/ scripts/` reports 277 files
  "would reformat" against the committed style (magic-trailing-comma
  expansion, comment placement in import blocks). Pre-existing; the CI
  "Formatting check" step has no run history. Reformatting 277 files is
  outside deployment-closure scope (it would churn the certified codebase,
  including ADR-021 frozen BCs) — tracked as a limitation.
- **Pin drift:** requirements.txt pins `ruff==0.16.1`; the certified venv
  runs 0.15.22. Against 0.16.1 the same `ruff.toml` yields 47 new findings
  (I001 import sorting, UP037 quoted annotations, RUF023 slots, PLR1722
  exit(), DTZ011 today(), PLW1510 run-check) on `app/ scripts/`. Tooling
  reconciliation is a governance decision, not a deployment-closure action.

# 4. Reading the CI gates

| CI step | Against certified venv | Against pinned 0.16.1 |
|---|---|---|
| `ruff format app/ --check` | 277 pre-existing drift files | same (formatter style unchanged) |
| `ruff check app/` | clean (0) | 47 findings (new rules) |
| `mypy app/` | clean | clean (pin matches) |
| Full test suite | 2,408 passed (Phase 2 rerun) | n/a (behavioral) |

Any lint-gate failure on the canonical branch must be read against this
baseline: pre-existing drift is tracked here; new findings (like the
Phase-2 files) are gate-blocking.