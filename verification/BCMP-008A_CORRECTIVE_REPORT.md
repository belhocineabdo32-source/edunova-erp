# BCMP-008A — Corrective Sprint: Finance Domain Modernization

| | |
|---|---|
| **Sprint** | BCMP-008A (Corrective Sprint) |
| **Business Context** | Finance (Accounts Receivable) |
| **Status** | **CORRECTIVE — COMPLETE, READY FOR BCMP-008AR** |
| **Governance** | ADR-035 (APPROVED — FROZEN); BCMP-PC-001; BCMP Execution Standard (OGR-001) |
| **Repository** | `~/OneDrive/Desktop/EduNova/edunova-erp` |
| **Branch** | `chore/tech-003-repository-hygiene` |
| **Source of truth** | `verification/BCMP-008R_CERTIFICATION_REVIEW.md` (F-1 + INFO-1/2/3) |
| **Scope** | **Docs-only.** F-1 correction + INFO documentation. Zero runtime / schema / migration / API / test / permission / seed changes. Zero commits. |
| **Date** | 2026-08-05 |

---

## 1. Finding

**F-1 (LOW, documentation)** — `verification/BCMP-008_IMPLEMENTATION_REPORT.md`
§2.1 ("Phase 1 — Zero-consumer / import / runtime audits") contained a row
claiming the seven island tables were present in live PostgreSQL at HEAD:

> *"Fictional tables | HEAD live PG: 7 island tables present
> (`billing_accounts`, `payment_requests`, `payments`, `refunds`,
> `credit_transfers`, `ledger_entries`, `cash_sessions`) with 0 rows"*

This assertion contradicts the Discovery (source of truth), ADR-035, the
other sprint documents, and live PostgreSQL.

---

## 2. Evidence (contradicting the pre-fix claim)

| Source | Statement | Verified |
|---|---|---|
| `verification/BCMP-008_DISCOVERY_REPORT.md` (M-1 / M-4) | island invents 7 tables "…of which **ZERO exist in live PostgreSQL**"; "**none exist in `information_schema`**" | re-read this sprint |
| `docs/architecture/adr/ADR-035-finance-domain-modernization.md` §1 | "…**7 persistence tables of which ZERO exist in live PostgreSQL**" | re-read this sprint |
| Live PostgreSQL (dev `edunova`) | `information_schema`: **34 public tables**; query for `billing_accounts`, `payment_requests`, `refunds`, `credit_transfers`, `ledger_entries`, `cash_sessions` → **0 rows** | re-run this sprint |
| Migration `c9d4e5f6a7b8` | additive-only (`tenant_id` + `version` + 3 indexes); **no drops** — a 7-table state could never have existed at HEAD and then disappeared | source re-read |
| CHANGELOG / HANDOFF / PROJECT_STATUS | "the 7 fictional tables **never created** — PG roundtrip asserted" | consistent |

**Conclusion:** the island's 7 tables never existed in production; the
pre-fix report row was an inaccurate assertion-list entry. The delivered
implementation itself was correct (no fictional tables anywhere), which is
why this is LOW and documentation-only.

---

## 3. Fix (applied)

`verification/BCMP-008_IMPLEMENTATION_REPORT.md` §2.1 — the "Fictional
tables" audit row now reads:

> *"The island's 7 fictional tables (`billing_accounts`, `payment_requests`,
> `payments` ⚠ name-collision with the live production table, `refunds`,
> `credit_transfers`, `ledger_entries`, `cash_sessions`) **never existed in
> live PostgreSQL** — ZERO of them present in `information_schema`
> (Discovery M-4; ADR-035 §1). Confirmed again at BCMP-008A: 34 public
> tables, 0 island tables, 0 rows in the 3 production tables. |
> never created, never referenced by production code"*

The report's remaining references (§1 "the 7 fictional tables are never
created") were already consistent and were left untouched. **No other file
was changed.**

---

## 4. Verification (post-fix consistency)

| Source | Now states | Result |
|---|---|---|
| `verification/BCMP-008_IMPLEMENTATION_REPORT.md` | ZERO island tables ever existed in production (fixed row; §1 consistent) | ✓ |
| `verification/BCMP-008_DISCOVERY_REPORT.md` | ZERO exist in live PG / `information_schema` | ✓ |
| `docs/architecture/adr/ADR-035-finance-domain-modernization.md` | ZERO exist in live PostgreSQL | ✓ |
| Live PostgreSQL (dev `edunova`) | 34 public tables; 0 island tables; 0 rows in `financial_contracts` / `invoices` / `payments` | ✓ |

Documentation is now internally consistent: **implementation report =
Discovery = ADR-035 = live PG = CHANGELOG/HANDOFF/PROJECT_STATUS**.

---

## 5. Regression (quality gates re-run, must remain identical to BCMP-008R)

| Gate | BCMP-008R | BCMP-008A (re-run) | Result |
|---|---|---|---|
| pytest (full suite) | 2,020 passed / 0 failed | **2,020 passed / 0 failed** (291 warnings) | IDENTICAL ✓ |
| ruff `app scripts` | All checks passed | All checks passed | IDENTICAL ✓ |
| ruff finance files + finance tests | All checks passed (0 finance errors) | All checks passed | IDENTICAL ✓ |
| mypy `app` | 540 source files, no issues | **540 source files**, no issues | IDENTICAL ✓ |
| compileall `app` | exit 0 | exit 0 | IDENTICAL ✓ |
| configure_mappers | OK | OK | IDENTICAL ✓ |
| OpenAPI | 83 paths / 113 methods; 8 finance paths; 0 `/billing` | **83 paths / 113 methods**; 8 finance paths; 0 `/billing` | IDENTICAL ✓ |
| alembic heads / current | `c9d4e5f6a7b8` (head) / dev current == head | **`c9d4e5f6a7b8` (head)** / dev current == head | IDENTICAL ✓ |

No runtime, schema, migration, API, test, permission or seed artifact was
touched — regression identity is expected and confirmed.

---

## 6. INFO documentation (per BCMP-008R; documented, no action)

- **INFO-1 — dev DB permission seeding lags (pre-existing pattern).**
  Dev DB `edunova.identity_role_permissions` = 60 rows / 11 families; 0
  `finance.*` codes — equally 0 `assessment.*` / 0 `admission.*` (BCMP-006/
  007 also unseeded on dev DB; last seeding era = BCMP-005). Seed script
  carries the full idempotent family (super_admin + School Admin).
  Deployment-time concern only; runtime authorization coverage is proven
  by the API suite. **Documented; no fix** (out of F-1 scope; not a
  BCMP-008 regression).
- **INFO-2 — "220 island tests" (ADR-035 §13) vs 225 retired.** ADR
  ratified 220 (its own count of 3 files); implementation retired 225
  (136+61+23+5, measured at implementation). Covered by ADR-035's "exact N
  measured at implementation" clause; final arithmetic exact. ADR frozen —
  **documented; no edit**.
- **INFO-3 — Review hygiene (BCMP-008R).** BCMP-008R executed zero writes
  to the dev DB (verified start/end), zero commits, zero fixes; throwaway
  PG database + temp alembic ini were dropped/deleted. **Recorded; no
  action.**

---

## 7. Remaining Findings

| ID | Status |
|---|---|
| F-1 | **CLOSED** (this sprint) |
| INFO-1 | Documented (deployment-time note) |
| INFO-2 | Documented (ADR-clause reconciliation) |
| INFO-3 | Recorded (review hygiene) |

**No new findings introduced.**

---

## Final Status

**BCMP-008A — CORRECTIVE COMPLETE. F-1 closed; documentation internally
consistent (implementation report = Discovery = ADR-035 = live PG); full
regression identical (2,020/0; mypy 540; OpenAPI 83/113; alembic single
head `c9d4e5f6a7b8` current==head).**

**No commits made** — stage-7 commit remains pending BCMP-008AR focused
review (OGR-001: certification restored only on PASS).
**Next: BCMP-008AR.**
