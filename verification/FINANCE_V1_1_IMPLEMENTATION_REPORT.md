# BCMP-014 — Finance v1.1 Refunds AR Extension (ADR-040) — IMPLEMENTATION REPORT

**Status:** ✅ COMPLETE — all mandated gates green, zero commits
**Milestone:** BCMP-014 (numbering resolution below)
**ADR:** ADR-040 (APPROVED → FROZEN) — Finance v1.1 Refunds AR Extension
**Repo:** `edunova-erp` — branch `chore/tech-003-repository-hygiene` — HEAD `de9cd3a638f19b23be0d564e909d21f5de844d10` (**unchanged — zero commits**)
**Implementation date:** 2026-08-11 (authorized cycle; Board act = this report's authorization)

---

## 1. Numbering resolution (evidence-based, resolved FIRST)

Grep across `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md`, `ADR_INDEX.md`, `ARCHITECTURE_HISTORY.md`:

- BCMP-001…BCMP-012 used sequentially (BCMP-008 ×2, BCMP-009 ×4, BCMP-010 ×2, TECH-003 ×25).
- **BCMP-013 appears 4× — every occurrence is the Scheduling Phase-0 reservation (NOT AUTHORIZED).**
- No BCMP-014 and no FBC-* identifiers anywhere in the registers.

**RESOLUTION: BCMP-014 = Finance v1.1.** No code was written under an invented milestone number; BCMP-013 remains reserved for Scheduling (untouched, still NOT AUTHORIZED). Register entries for BCMP-014 are governance acts (Stage-7 record) and were NOT performed in this cycle.

## 2. Scope executed (Option A exactly — ADR-040 §3/§4)

Refunds inside the certified Finance/AR BC as **separate immutable financial facts**: `refundable = SUM(payments) − SUM(prior refunds)` per invoice (RT-1). NO GL/ledger/double-entry, NO cash ledger, NO bank recon, NO payment gateway, NO approval workflow, NO invoice-status machine (status token `RECORDED` only — RT-2 single-step), NO `REFUNDED`/`PARTIALLY_REFUNDED` statuses (RT-5: invoice status untouched), NO distributed transactions (RT-6: two commands, retry-safe).

## 3. Files changed / created

**Created (11):**

| File | Purpose |
|---|---|
| `backend/alembic/versions/b14c2d3e4f5a_bcmp014_finance_refunds.py` | ONE additive migration (revision `b14c2d3e4f5a`, down `a98ef970128f`) |
| `backend/app/domains/finance/entities/refund.py` | Refund aggregate (immutable money-out fact; RECORDED token; guards A-1/RT-3) |
| `backend/app/domains/finance/events/refund_recorded.py` | RefundRecorded (the single new v1.1 event) |
| `backend/app/domains/finance/repositories/refund_repository.py` | Domain RefundRepository ABC (add-only, tenant-scoped) |
| `backend/app/infrastructure/persistence/finance/refund_repository.py` | SqlAlchemyRefundRepository (add-only; idempotency unique; `_scoped`) |
| `backend/scripts/smoke_finance_refunds_pg.py` | Live-PG smoke (ADR-040 §21) — **PASS** |
| `backend/scripts/smoke_finance_refunds_runtime.py` | uvicorn runtime smoke — **PASS** |
| `backend/tests/domains/finance/test_refund_domain.py` | 10 domain tests |
| `backend/tests/application/finance/test_refund_application.py` | 22 application tests |
| `backend/tests/infrastructure/finance/test_refund_repository.py` | 9 infrastructure tests |
| `backend/tests/api/business/test_refund_api.py` | 18 API end-to-end tests |

**Modified (16):** `app/api/v1/finance.py` (+4 endpoints, probe, DI), `app/application/finance/{commands,queries,dtos,handlers}.py`, `app/domains/finance/{identifiers,entities/__init__,events/__init__,repositories/__init__}.py`, `app/infrastructure/persistence/finance/{finance_tables,finance_mapper}.py`, `app/models/billing.py` (Refund ORM anchor for the shared sqlite schema), `app/schemas/finance.py`, `backend/scripts/seed_identity_roles.py` (+2 codes × 2 roles), `tests/application/finance/test_finance_application.py` (CancelContractHandler signature + guard assertions), `tests/infrastructure/identity/test_seed_identity_roles.py` (canonical 90 → 94; per-role 27→29 / 55→57 / 8).

## 4. Migration (`b14c2d3e4f5a`)

Single additive `create_table("refunds")` + `create_index("ix_refunds_tenant_id")`; **zero changes to the 3 certified tables** and to any other table; legacy data migration: NONE (new table, 0 rows). Columns per ADR-040 §7: `id` VARCHAR(36) PK, `tenant_id` VARCHAR(36) NOT NULL (NO legacy `school_id` mirror — new table without legacy counterpart), `contract_id`/`invoice_id`/`payment_id`(NULL) reference-only named FKs (`fk_refunds_*`), `amount` Numeric(12,2), `reason` VARCHAR(500) NOT NULL (RT-3), `status` VARCHAR(20) NOT NULL server_default `'RECORDED'` (single token, NO enum — ADR-040 §15), `return_method` VARCHAR(20) NULL / `external_reference` VARCHAR(100) NULL (RT-4 data-only), `idempotency_key` VARCHAR(64) NOT NULL, `created_at` timestamptz server_default now(), `version` INTEGER server_default '1' (A-8 vacuous — no mutation surface). Unique `uq_refund_idempotency_per_tenant (tenant_id, idempotency_key)` — ADR-040 §15 implementation-review resolution (A-7 DB-level dedup). Downgrade drops index + table only.

**Throwaway-PG roundtrip (edunova_014):** full-chain upgrade empty→head **PASS** → verify (13 cols, 3 FKs, index, unique) → downgrade → `a98ef970128f` + refunds absent + certified tables intact → re-upgrade → identical structure → **PASS**. Scratch DB dropped. **Dev DB untouched** (verified: `alembic_version = a98ef970128f`, no `refunds` table; dev finance rows unchanged 0/0/0).

> ⚠️ **INFO-01 (process)**: the first alembic invocation resolved `sqlalchemy.url` from `alembic.ini` (dev DB), NOT the `DATABASE_URL` env var — the migration applied to the dev DB once. Immediate operator remediation: `alembic downgrade a98ef970128f` (exactly the designed rollback path) restored the dev DB to the certified head; verified afterwards. Root cause documented: `alembic/env.py` reads `config.get_main_option("sqlalchemy.url")`; the roundtrip/smokes thereafter used the alembic Python API with explicit URL override. No data was touched (0-row migration) and the downgrade proved reversibility in passing.

## 5. Domain decisions (ADR-040 §7/§8/§15)

- **Refund** = `kw_only` dataclass AggregateRoot[RefundId]; fields REQUIRED per §7 table; `payment_id` nullable and NEVER set by v1.1 commands (invoice-scoped refunds — command has no payment_id, per §13 body).
- Guards at domain: A-1 amount > 0; RT-3 reason required free text (audit-integrity under A-9). The A-2 cap lives at the application layer (needs payments + prior refunds).
- Status = module constant `REFUND_STATUS_RECORDED = "RECORDED"` — single token, no enum, no status machine (RT-2 single-step; §15 deferral resolved at implementation review).
- Immutability: no `update`/`delete`/`cancel` methods on the entity; repository is add-only; version stays 1 (A-8 vacuous; stale-fail mandated test covered via certified-surface regression + no-update-surface tests).
- Event: `RefundRecorded(refund_id, tenant_id, contract_id, invoice_id, payment_id|None, amount, reason, status, return_method|None, external_reference|None, idempotency_key, created_at)` — post-commit, tenant-aware, catalog-only.

## 6. Application decisions (ADR-040 §11/§12/§13)

- **CreateRefundCommand**(tenant_id, invoice_id, amount, reason, idempotency_key, return_method=None, external_reference=None) — tenant from ICurrentUser only.
- Handler order: idempotency replay (existing record, `replayed=True`, no duplicate event) → invoice tenant parity 404 → contract tenant parity 404 → **scope: refunds only on ACTIVE contracts** (ADR-040 §10 — post-cancel refunds NOT SUPPORTED; lifecycle violation → 409 CONFLICT, certified convention) → refundable = Σpayments − Σprior refunds; refundable ≤ 0 → VALIDATION 400 (ADR-040 §9 zero-payment NOT SUPPORTED); amount > refundable → VALIDATION 400 (legacy `PaymentAmountException` parity) → `Refund.create` → add → UoW commit → publish post-commit.
- **CancelContractHandler amendment (RT-6)**: the certified delete guard is **conditionalized, never removed** — per invoice, cancel is blocked (409, same message spirit + coverage numbers) while Σrefunds < Σpayments; allowed exactly when refunds cover all payments. Constructor gains the refunds repository. Refunds survive a failed cancel (no rollback coupling); retry after coverage succeeds; no distributed transactions.
- Queries: GetRefundById (404 parity), ListRefundsByInvoice, ListRefundsByContract (tenant-scoped).
- DTO: RefundDTO (no version exposure; tenant_id carried; school_id mirrored at the schema boundary).

## 7. API surface (ADR-040 §13/§14/§19)

| Method | Path | Permission | Success | Errors |
|---|---|---|---|---|
| POST | `/finance/refunds` | `finance.refund_create` | **201** (new record); **200** (idempotency-key replay, same record) | 400 VALIDATION / 404 / 409 / 422 (`extra="forbid"`) |
| GET | `/finance/refunds/{id}` | `finance.refund_view` | 200 | 403 probe / 404 |
| GET | `/finance/invoices/{id}/refunds` | `finance.refund_view` | 200 list | 403 probe / 404 |
| GET | `/finance/contracts/{id}/refunds` | `finance.refund_view` | 200 list | 403 probe / 404 |

- **NO DELETE route** (405 verified) and no update surface — refunds are immutable facts; no version in any response (ADR-028 P4); `extra="forbid"` (client `tenant_id` → 422).
- Path references (refund/invoice/contract ids in the URL) → ownership probe → 403; body references (invoice_id inside POST /finance/refunds) → no probe exists → handler tenant parity → 404 (certified convention: path refs 403, body refs 404).
- Schemas: `RefundCreate {invoice_id, amount: Decimal(gt=0, max_digits=12, decimal_places=2), reason (required free text, ≤500), idempotency_key ≤64, return_method? ≤20, external_reference? ≤100}`; `RefundResponse {id, school_id (tenant mirror), contract_id, invoice_id, payment_id?, amount, reason, status, return_method?, external_reference?, created_at}` — no version.
- OpenAPI: **before 85 paths / 114 ops → after 89 paths / 118 ops** (+4 paths, +4 ops — exactly the ratified endpoints).

## 8. RBAC (ADR-040 §14 / RT-2)

- Two new codes: `finance.refund_view`, `finance.refund_create` — added to **super_admin AND School Admin** (Teacher unchanged); claims-backed via `require_permission`, tenant from `ICurrentUser.tenant_id` (no client tenant_id, no approval machinery).
- Canonical seed: **super_admin 27→29, School Admin 55→57, Teacher 8 → total 90→94**; idempotent (run1 == run2, seed tests); no pruning of existing codes; no permission-code enums added.
- ⚠️ **INFO-02 (count discrepancy resolved)**: the authorization brief stated "90 → 92", but ADR-040 §14 ratifies BOTH codes on BOTH roles ⇒ +4 assignments = **94** (29+57+8). The frozen ADR governs; per-role targets 29/57/8 are verbatim; the seed tests assert the per-role matrix and total (94). Documented here as the authoritative interpretation.

## 9. Testing — mandated gate categories → coverage

| # | Mandated category | Evidence |
|---|---|---|
| 1 | creation (201 + shape) | API `test_create_201_and_response_shape`; app happy path |
| 2 | reason required | domain guards (empty/whitespace → InvalidFinanceResultError); API 400/422; app 400 |
| 3 | zero/negative rejection | domain parametrized 0/-1; schema `gt=0` |
| 4 | over-refundable rejection | app + API + PG smoke (250.01/60.01 → 400) + runtime (60.01 → 400) |
| 5 | multiple payments summed cap | app `test_multiple_payments_cap_is_summed` |
| 6 | multiple refunds reduce refundable | app `test_prior_refunds_reduce_refundable`; API 2×refund; PG smoke |
| 7 | full refund | app + API + PG smoke + runtime |
| 8 | remaining amount | app + API + PG smoke (exhausted cap → 400) |
| 9 | idempotency | app replay (same id, no event); repo unique-violation; API 200-same-record; PG smoke; runtime replay 200 |
| 10 | immutability | domain no-mutation-surface; repo no update/delete; PG smoke version stays 1 |
| 11 | tenant isolation | repo `_scoped`; app cross-tenant 404; API 403 path probe / 404 body; PG smoke; runtime probes |
| 12 | authorization | API viewer 403 create; no-delete 405; seed matrix |
| 13 | 403/404 parity | API missing invoice 404; cross-tenant read 403; body 404 |
| 14 | stale-version ConflictError | certified surface regression (`test_cancel_twice_409` etc. — finance suite green); no-update surface test (version constant) |
| 15 | refund→cancel ordering | app `test_refund_then_cancel_two_commands`; API; PG smoke; runtime |
| 16 | cancel guard 409 preserved | app `test_uncovered_payments_still_409` + partial 409; API; PG smoke; runtime |
| 17 | retry after cancel failure | app (failed cancel → refund persists → retry succeeds) |
| 18 | invoice status unchanged | app `test_invoice_status_and_payments_unchanged`; API PARTIALLY_PAID assert; PG smoke; runtime |
| 19 | payment immutability | app payments-before == payments-after; PG smoke row count |
| 20 | duplicate request | idempotency categories (9) |
| 21 | migration roundtrip | §4 throwaway-PG roundtrip PASS |
| 22 | API contract | `extra="forbid"` 422; response shape; OpenAPI diff |
| 23 | event dispatch | app post-commit RefundRecorded (single event); PG smoke capture; replay emits none |
| 24 | regression | §10 counts |

**Counts:** domain 10 + application 22 + infrastructure 9 + API 18 = **59 new tests**; seed tests updated (8, still green).

## 10. Regression

- Finance vertical (domains/application/infrastructure + finance API + refund API + seed): **159 passed**.
- **Full suite: 2,478 passed / 0 failed** (baseline 2,416 + 62 net new incl. parametrization).

## 11. Quality gates

| Gate | Result |
|---|---|
| pytest | **2,478 passed / 0 failed** |
| ruff `app/ scripts/` | **All checks passed** (0 findings) |
| ruff `tests/` | 21 findings — pre-existing baseline (ID-008A documented); **0 from BCMP-014 files** |
| mypy `app/` | **Success: no issues found in 607 source files** (baseline 603 + 4 new modules) |
| mypy new smoke scripts | Success (2 files) |
| compileall | **PASS** |
| configure_mappers | **PASS** |
| OpenAPI | 85→89 paths; 114→118 ops |
| Alembic | single head `b14c2d3e4f5a`; current == head on scratch after upgrade/re-upgrade |
| Throwaway-PG roundtrip | **PASS** (upgrade → verify → downgrade → verify → re-upgrade → verify → drop) |
| Live PG smoke (edunova_014) | **PASS** — creation, amount guard, idempotency, multi+full refund, events/status, invoice/payment unchanged, 409 preserved, refund→cancel, tenant isolation, immutability; re-run PASS (re-runnable); scratch dropped |
| Runtime smoke (uvicorn) | **PASS** — /openapi.json /docs / /health 200; unauthenticated 401; login+switch; contract→payment→refund 201→replay 200→over 400→partial 409→invoice unchanged→full 200; tenant-B 403 path / 404 body |

## 12. Non-goals (explicitly NOT implemented — scope control respected)

No GL/ledger/double-entry; no cash-management/bank recon; no payment-gateway/provider integration (RT-4 recording-only); no approval workflow (RT-2); no invoice-status change (RT-5); no refund-then-cancel combined command or distributed transactions (RT-6); no partial-refund policies beyond RT-1 cap; no reason taxonomy; no `payment_id` in the v1.1 command surface; no DELETE/update refund routes; no new tenant/identity model; no changes to the 3 certified tables; no Constitution/register changes; **zero commits**.

## 13. INFO findings & deviations

- **INFO-01** alembic.ini URL vs env override (see §4) — remediated; process note for future scratch runs (use the alembic Python API with `cfg.set_main_option("sqlalchemy.url", scratch)`).
- **INFO-02** canonical count 92-in-brief vs 94-per-ADR-040 §14 (see §8) — ADR governs.
- **INFO-03** runtime smoke self-provisions identity users (idempotent) and re-runs clean (children-first DELETE on the scratch DB only).
- **Deviations (all documented, none scope-breaking):** cancel-guard 409 message extended with coverage numbers (semantics unchanged); refunds restricted to ACTIVE contracts (ADR-040 §10 — the only lifecycle-consistent reading; post-cancel NOT SUPPORTED → 409); `RefundResponse.payment_id` present-but-null (ADR-040 §7 field, v1.1 never sets it); smoke enrollment anchors include the certified reference tables (PG FKs).
- **STOP conditions reviewed:** none triggered (no GL need, no provider integration, no status redesign, no payment mutation, no distributed tx, no cross-BC ownership change, no new tenant model, no new ADR need, no migration incompatibility, no unexpected regression, numbering resolved).

**Governance:** ZERO COMMITS — HEAD remains `de9cd3a638f19b23be0d564e909d21f5de844d10`; no registers touched; **certification NEXT (ind
ependent read-only review)**; Stage-7 two-commit release is a later governance act, not part of this authorization.
