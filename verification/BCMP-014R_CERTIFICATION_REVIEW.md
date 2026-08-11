# BCMP-014R — INDEPENDENT CERTIFICATION REVIEW
## Finance v1.1 Refunds (BCMP-014 / ADR-040)

| | |
|---|---|
| **Reviewer** | Independent Certification Board (ICB) |
| **Mode** | INDEPENDENT READ-ONLY — zero source mutations; no commits |
| **HEAD before review** | `de9cd3a638f19b23be0d564e909d21f5de844d10` |
| **HEAD after review** | `de9cd3a638f19b23be0d564e909d21f5de844d10` |
| **ADR** | ADR-040 — APPROVED → FROZEN (read in full, 331 lines) |
| **Migration under review** | `b14c2d3e4f5a` ← `a98ef970128f` |
| **Date** | 2026-08-11 |
| **Deliverable** | this report (only artifact created by the reviewer) |

**Method:** every claim in the implementation report was re-executed independently; the implementation report was used only as a claim source, never as evidence. All evidence below is first-hand: source inspection, live test runs, live HTTP probes, live PostgreSQL DDL inspection, git diff audit.

---

## 1. Certification scope

Certify BCMP-014 (Finance v1.1 Refunds — ADR-040, Option A Minimal AR Refund Extension) against the frozen ADR-040 design contract: invariants A-1…A-10, boundary (§3/§4), ledger exclusion (§17), cancellation interaction (§10), API surface (§13), authorization (§14), persistence (§15/§16), tenant isolation (§19), acceptance criteria (§25), and the §21 certification contract. Scope control: any divergence = FAIL; defects are recorded, never fixed.

## 2. Baseline

- HEAD `de9cd3a…` (unchanged before/after; zero commits during implementation and review).
- Working tree before review: 38 entries (16 modified backend files, 11 new backend files, governance artifacts) — all authorized BCMP-014 scope (§22).
- Dev PostgreSQL: `alembic_version = a98ef970128f`, no `refunds` table, finance rows 0/0/0, identity_role_permissions 93, identity_users 1 — verified pre- and post-review (§23).

## 3. Evidence inventory (all first-hand)

| # | Evidence | Result |
|---|---|---|
| E1 | ADR-040 read in full (R-1…R-10, A-1…A-10, §3–§26) | FROZEN, Option A |
| E2 | Source inspection: `entities/refund.py`, `events/refund_recorded.py`, `repositories/refund_repository.py` (ABC + SQLAlchemy), `handlers.py` (CreateRefund + CancelContract amendment), `api/v1/finance.py`, `schemas/finance.py`, migration `b14c2d3e4f5a`, `seed_identity_roles.py` | see §§4–11 |
| E3 | Prohibited-vocabulary grep (ledger/double-entry/cash/gateway/journal) over changed code | clean |
| E4 | Full pytest | **2,478 passed / 0 failed / 0 skipped / 0 errors** |
| E5 | New-test collection | **59 collected** (10 domain / 22 app / 9 infra / 18 API) |
| E6 | Finance+BCMP-008+Identity regression (claimed 159) | **159 passed** (exact set reproduced) |
| E7 | Wider finance+identity superset | 281 passed |
| E8 | ruff `app/ scripts/` | **All checks passed** (0 findings) |
| E9 | ruff `tests/` | 21 findings — all pre-existing files; **0 in BCMP-014 test files** |
| E10 | mypy `app/` | **Success: no issues in 607 source files** |
| E11 | compileall (app/scripts/alembic) | **PASS** |
| E12 | configure_mappers (full app registry) | **PASS** — 26 tables incl. `refunds` |
| E13 | Live OpenAPI measurement | **89 paths / 118 ops**; refund surface = 4 paths/4 ops |
| E14 | Alembic heads + history | **single head `b14c2d3e4f5a`**, linear chain |
| E15 | Fresh throwaway PG `edunova_014r` roundtrip | **PASS** (upgrade→verify→downgrade→verify→re-upgrade→verify) |
| E16 | Live PG smoke (real repos+UoW+events, scratch PG) | **SMOKE PASS** |
| E17 | Runtime smoke (real uvicorn + HTTP, scratch PG) | **RUNTIME SMOKE PASS** |
| E18 | Seed executed twice on scratch PG | run 1 == run 2 (idempotent); canonical 29/57/8 = 94 |
| E19 | git diff + status audit | only authorized BCMP-014 changes |
| E20 | Dev DB + scratch hygiene | dev untouched; scratch dropped |

## 4. ADR-040 compliance (check 1) — PASS

- **Option A confirmed**: refunds are a separate immutable AR fact inside the certified Finance/Accounts Receivable BC (single-writer Finance). No ownership drift: Finance is the only writer of `refunds`; contract/invoice/payment aggregates keep their writers; no cross-BC imports introduced (finance package imports stay within finance/shared).
- **No GL, no double-entry, no cash ledger, no payment gateway, no journal engine, no approval machinery** — E3 grep clean; no such tables in the migration; `Refund` has a single `RECORDED` status token with no status machine (RT-2); single-step authorized operation (no approve/execute codes — E18/E13 show only view/create); recording-only (RT-4 — no money-movement code exists anywhere).
- **No unrelated Finance redesign**: git diff confined to refund additive surface + cancel-guard conditionalization (§10).
- **Invariants A-1…A-10 mapped**: A-1 entity guard (amount>0); A-2 handler cap; A-3 tenant parity 404; A-4 reference existence 404; A-5/A-6 add-only repo + no invoice/payment writes on refund path (E16/E17 verified rows unchanged); A-7 idempotency key + DB unique + cumulative cap (F-3 note); A-8 version column present, mutation surface absent (vacuous — certified surface keeps ConflictError regression green); A-9 row+event audit (reason required, created_at, refs); A-10 per-contract total ≤ Σpayments via per-invoice caps (each invoice ≤ its Σpayments ⇒ contract total ≤ contract Σpayments).
- **Acceptance criteria §25 (10/10)**: RT-1…RT-6 ratified (governance record `ADR_040_RATIFICATION_REVIEW.md` — read); AR boundary held; no ledger machinery; tenant isolation PASS; immutability PASS; idempotency defined; migration additive single-head; rollback proven (E15); §21 checklist executed; BCMP-008 surface untouched (E19: no changes to certified tables' migrations; finance API diffs are additive).

## 5. Domain verification (check 13) — PASS

- `Refund` = `kw_only` dataclass `AggregateRoot[RefundId]`; fields match ADR-040 §7 (id, tenant_id, contract_id, invoice_id, payment_id nullable, amount Numeric(12,2), reason, status token, return_method/external_reference, idempotency_key, created_at, version).
- `create()` guards: amount > 0 (A-1) and required free-text reason (RT-3/A-9) → `InvalidFinanceResultError`; records exactly one `RefundRecorded`.
- **No mutation surface** on the entity (no update/delete/cancel methods); no `payment_id` accepted from v1.1 commands (invoice-scoped per §11 input list).
- Repository ABC: `list_by_invoice`, `list_by_contract`, `find_by_idempotency_key`, `add` — all tenant_id-parameterized; `IReadRepository` heritage.
- SQLAlchemy impl: `_scoped` tenant filter on every read; `add()` **refuses unscoped repositories** (`ValueError`); insert-only — no update/delete SQL anywhere (E16 immutability probe: version stays 1; row count unchanged).

## 6. Application verification (check 13) — PASS

- `CreateRefundHandler` order (verified in source): idempotency-key replay (existing record → `replayed=True`, no duplicate event) → invoice tenant parity 404 → contract tenant parity 404 → ACTIVE-only scope (non-ACTIVE → 409, ADR-040 §10 post-cancel NOT SUPPORTED — F-4) → refundable = Σpayments − Σprior refunds per invoice → refundable ≤ 0 → VALIDATION 400 (ADR-040 §9) → amount > refundable → VALIDATION 400 → `Refund.create` → add → UoW commit → post-commit publish.
- **Load → Execute → Save → Dispatch** certified pattern; handler owns no transaction (UoW injected).
- `CancelContractHandler` amendment: per-invoice `refunded_total < paid_total → CONFLICT 409` (certified guard conditionalized, never removed); refunds repo injected; application-layer evaluation only (contract aggregate untouched — §10 requirement).
- Queries: GetRefundById (404 parity), ListRefundsByInvoice/Contract — tenant-scoped.
- DTO: no version, no idempotency_key (ADR-028 P4); `school_id` mirrored at schema boundary only.

## 7. Infrastructure verification (checks 13) — PASS

- `refunds_table`: 13 columns; `tenant_id` NOT NULL (no legacy school_id mirror — new table); named FKs `fk_refunds_contract_id/invoice_id/payment_id` reference-only (no cascade, no backref writers); `uq_refund_idempotency_per_tenant (tenant_id, idempotency_key)`; `ix_refunds_tenant_id`; server defaults for status/created_at/version (ADR-040 §16); Numeric(12,2) parity.
- Mapper `row_to_refund`/`refund_to_row` restores/round-trips `_version`/`_base_version`.
- ORM anchor `Refund` in `app/models/billing.py` — registers `refunds` in `Base.metadata` (E12: 26 tables) so the shared sqlite chain stays schema-parity with the PG migration (ADR-040 §16). No `to_metadata` drift.
- No repository transaction ownership (commit-free repos; `SessionUnitOfWork` commits once per command).

## 8. API verification (check 9) — PASS

Live OpenAPI (E13): **89 paths / 118 ops**; refund surface exactly:

| Endpoint | Methods | Permission |
|---|---|---|
| `/finance/refunds` | POST (201; replay 200) | `finance.refund_create` |
| `/finance/refunds/{refund_id}` | GET | `finance.refund_view` |
| `/finance/invoices/{invoice_id}/refunds` | GET | `finance.refund_view` |
| `/finance/contracts/{contract_id}/refunds` | GET | `finance.refund_view` |

- **No DELETE refund route** (verified in OpenAPI methods and via API test `test_no_delete_route`).
- `RefundCreate` schema: `extra="forbid"` (client `tenant_id` → 422, verified by test + runtime probes), required `[invoice_id, amount, reason, idempotency_key]`, optional `[return_method, external_reference]`, amount `gt=0, max_digits=12, decimal_places=2`, reason ≤500, key ≤64, method ≤20, reference ≤100.
- `RefundResponse`: 11 props — `id, school_id, contract_id, invoice_id, payment_id, amount, reason, status, return_method, external_reference, created_at` — **no `version`, no `idempotency_key`** (checked against the live component schema).
- Errors: 400 VALIDATION, 403 (path-ref ownership probe), 404 (missing/body-ref non-disclosure), 409 (lifecycle/cumulative), 422 (extra fields); replay → **200 with same record** (runtime probe E17: REPLAY 200).
- 401 unauthenticated verified (E17: 401 GATE ok).

## 9. RBAC verification (check 6) — PASS

- Canonical seed matrix independently verified on scratch PG after TWO seed runs (E18): **super_admin 29 / School Admin 57 / Teacher 8 = 94**.
- `finance.refund_view` + `finance.refund_create` granted to **super_admin AND School Admin** (2 codes × 2 roles = 4 grants); Teacher: **0** refund grants; finance family per canonical role = 9 codes (7 certified + 2 new — no unrelated permissions changed; E19 diff shows only the 2×2 additions).
- **Idempotency run 1 == run 2**: two sequential seed executions produced identical counts (second run added nothing); seed tests (`test_first_seed_creates_exactly_94_assignments`, `test_second_seed_idempotent`) green in E4/E6.
- ADR-040 §14 text says "canonical 92" but its own grants (27+2 / 55+2 / 8) sum to **94** — implementation follows the ratified semantic (both codes × both roles); seed asserts 29/57/8/94. **F-1 (INFO)** — ADR arithmetic slip; semantic honored; no unrelated change.
- Runtime-smoke test roles on the scratch DB carry the finance family (expected provisioning artifacts of the runtime script; they exist only on the throwaway DB and are not part of the canonical snapshot) — **F-5 (INFO)**.

## 10. Tenant verification (check 7) — PASS

- Tenant derived **exclusively** from `ICurrentUser.tenant_id` (`get_current_tenant` dependency); `RefundCreate` accepts no tenant field (`extra="forbid"`).
- Repository-level scoping: every read filtered by tenant; unscoped `add()` refused (ADR-028 §9).
- Cross-tenant create (body reference) → **404** (non-disclosure, ADR-040 §19 "or 404"); cross-tenant read (path reference) → **403** (ID-008A ownership probe). Verified: app tests (`test_cross_tenant_invoice_404`, `test_get_by_id_cross_tenant_404`), API tests (`test_cross_tenant_create_403`, `test_cross_tenant_read_403`), PG smoke (TENANT ISOLATION ok), runtime smoke (AUTH PROBES ok: tenant-B token on tenant-A refund → 403; tenant-B create on tenant-A invoice → 404).
- Same idempotency key across tenants is legal (repo test `test_same_key_different_tenant_is_legal`) — unique constraint is per-tenant by construction.

## 11. Migration verification (checks 14/15/24) — PASS

- Structure (E14): revision `b14c2d3e4f5a`, `down_revision = a98ef970128f`; **single head**, linear chain (13 prior revisions); exactly one new migration file (E19); no branch labels/depends_on.
- Additive: `create_table("refunds")` + `create_index("ix_refunds_tenant_id")` only; **zero DDL on financial_contracts / invoices / payments** (verified against full migration source); downgrade drops index + table only; no data migration (0-row new table).
- Constraints verified live (E15): 13 columns in ADR-040 §7 order; 3 named FKs; unique `uq_refund_idempotency_per_tenant`; index `ix_refunds_tenant_id`; server defaults present.
- **current == head** verified on the throwaway PG after upgrade and re-upgrade (`alembic_version = b14c2d3e4f5a`).
- **F-3 (INFO)**: ADR-040 §15/§16 deferred the idempotency unique constraint "to implementation evaluation" — the implementation added `uq_refund_idempotency_per_tenant` with documented rationale (A-7 money-fact DB-level dedup; concurrent duplicate submission must never double-refund). This is the delegated evaluation's outcome, the stronger reading of A-7, and consistent with the composite-PK precedent (role_permissions). No violation.

## 12. PostgreSQL verification (checks 16/17) — PASS

- **Roundtrip (E15, fresh throwaway DB `edunova_014r`)**: full-chain upgrade empty→head → verified `b14c2d3e4f5a`, refunds present (13 cols/3 FKs/unique/index), certified tables intact → **downgrade to `a98ef970128f`** → refunds dropped, certified tables preserved (legacy state intact) → **re-upgrade** → schema byte-identical (same 13 cols/3 FKs/unique/index) → **PASS**.
- **Live PG smoke (E16)**: real repositories + UoW + event sink against the scratch DB at head — creation, amount guard, idempotency replay, multiple+full refund, refundable exhaustion, RefundRecorded post-commit, invoice status/rows unchanged, payment rows unchanged, cancel-guard 409 preserved (uncovered), refund→cancel 200, cross-tenant isolation, immutability (no update path; version stays 1), zero money execution — **SMOKE PASS**.
- **Runtime smoke (E17)**: real uvicorn on the scratch DB — /openapi.json, /docs, /, /health → 200; unauthenticated → 401; login+tenant claim → token; contract 201 → payment 201 → refund 201 → replay **200** → over-refund **400** → cancel **409** (uncovered) → invoice status unchanged (PARTIALLY_PAID) → full refund → cancel **200**; tenant-B probes: path 403 / body 404 — **RUNTIME SMOKE PASS**.
- Scratch DB **dropped** after all runs (E20); dev DB untouched (§23).

## 13. Testing verification (checks 19/21) — PASS

- Full suite (E4): **2,478 passed / 0 failed / 0 skipped / 0 errors** (329 warnings — pre-existing baseline; verified identical warning shape to baseline runs). Matches claim exactly.
- New tests (E5): **59 collected** — domain 10, application 22, infrastructure 9, API 18. Scope inspected (all 24 mandated gate categories present — see matrix §19): A-1/A-2/RT-3 domain guards incl. parametrized zero/negative; multi-payment summed cap; multi-refund reduction; full-refund exhaustion; replay same-record; duplicate-key DB rejection + cross-tenant key legality; cross-tenant 403/404; viewer 403 create; no-DELETE 405; extra-field 422; reason required; ACTIVE-only 409; cancel 409 uncovered/partial; full-refund unlocks cancel; refund-then-cancel two commands; invoice/payments unchanged; repository add-only + unscoped refusal + no version mutation surface.
- Regression (E6): the claimed 159-set reproduced exactly (**159 passed**); wider finance+identity superset 281 passed (E7). BCMP-008 certified surface (contracts/invoices/payments creation, payment recording, cancellation incl. `test_cancel_twice_409` at app+API layers, version/ConflictError infra tests) — all green.
- Claimed test counts verified by collection, not by counting files.

## 14. Regression verification (check 21) — PASS

- Finance vertical (domains+application+infrastructure+finance API+refund API+seed): **159 passed** (E6).
- Wider: finance + identity suites: 281 passed (E7).
- BCMP-008 dependent contexts: finance API regression included in both sets; enrollment parity and F3 authorization unaffected (no enrollment/identity code changed — E19; full suite green E4).
- No regression in contracts/invoices/payments/recording/cancellation/authorization (E4/E6/E7 + PG/runtime smokes exercised the real flows end-to-end).

## 15. Quality gates (check 22) — PASS

| Gate | Result |
|---|---|
| ruff `app/ scripts/` | **All checks passed!** (0 findings — exact output) |
| ruff `tests/` | 21 errors — file-attribution shows **0 in BCMP-014 files** (all pre-existing baseline; grep for `test_refund|test_seed_identity` = 0 hits) |
| mypy `app/` | **Success: no issues found in 607 source files** |
| compileall `app/ scripts/ alembic/` | **PASS** (no errors printed) |
| configure_mappers (full app registry) | **PASS** — 26 tables registered incl. `refunds` |

## 16. OpenAPI verification (checks 9/23) — PASS

- Measured live: **89 paths / 118 operations** (E13) — matches claim.
- Delta attribution: git diff shows the API surface change is confined to `app/api/v1/finance.py`; the only new paths are the 4 ratified refund endpoints (1 POST + 3 GET). 85/114 → 89/118 = **+4 paths / +4 ops**; no other operation added, removed, or altered anywhere in the document (verified by diff scope + endpoint enumeration).
- No unexpected operations. ADR-040 §20 estimated "+6 ops" — the estimate was for informational purposes ("to be certified at implementation"); actual +4 matches the 4 ratified endpoints exactly. **F-2 (INFO)**.
- No DELETE; no version/idempotency_key exposure in response schemas (verified against live component schemas).

## 17. Governance verification (check 23) — PASS

- **HEAD before == HEAD after == `de9cd3a…`** (verified at review start and end).
- Zero commits during implementation (git log tip un
changed) and zero reviewer mutations (only this report created).
- ADR-040 remains FROZEN (not modified — governance artifact; no diff).
- Constitution/registers: no modifications in the implementation diff (only backend files modified; registers untouched).
- Dev DB: `a98ef970128f`, no refunds table, finance rows 0/0/0, identity_role_permissions 93, identity_users 1 — matches pre-implementation policy state.
- Throwaway DB `edunova_014r` dropped; earlier scratch `edunova_014` also absent.

## 18. Zero-diff / scope audit (check 25) — PASS

- Modified (16): all Finance/BCMP-014 additive — api/v1/finance.py, application/finance/{commands,dtos,handlers,queries}.py, domains/finance/{identifiers,entities/__init__,events/__init__,repositories/__init__}.py, infrastructure/persistence/finance/{finance_tables,finance_mapper}.py, models/billing.py (+Refund anchor), schemas/finance.py, scripts/seed_identity_roles.py, tests/application/finance/test_finance_application.py (CancelContractHandler signature/guard), tests/infrastructure/identity/test_seed_identity_roles.py (94-matrix).
- Created (11): 1 migration, 4 domain/infra modules, 2 smoke scripts, 4 test files.
- **Not touched**: certified migrations (financial_contracts/invoices/payments live in `c9d4e5f6a7b8` — no diff), certified models (billing.py diff is additive-only Refund anchor), Identity architecture (only seed + seed test), unrelated BCs, ADR-040, Constitution, historical governance rows/registers.
- No deleted files; no unexpected files; migration count = +1 exactly.
## 19. Certification matrix (27 checks)

| # | Check | Result | Evidence |
|---|-------|--------|----------|
| 1 | ADR-040 compliance (Option A; no GL/ledger/gateway/approval; no drift) | PASS | E1, E3, E19 |
| 2 | Refund amount rule (RT-1 cap; A-1/A-2; multi-payment; multi-refund; full; remaining; exhausted; precision) | PASS | E2, E5, E16, E17 |
| 3 | Partial/full refund matrix §9 (zero-payment 400; partial; full; cumulative) | PASS | E5, E6, E16, E17 |
| 4 | Immutability (no update/delete; add-only; version behavior; payments/invoices unchanged) | PASS | E2, E5, E16 |
| 5 | Idempotency (same tenant+key; replay; duplicate prevention; cross-tenant; unique constraint) | PASS | E2, E5, E15, E16, E17 |
| 6 | RBAC (94 canonical; 29/57/8; 2×2 codes; Teacher 0; idempotent seed; no unrelated changes) | PASS | E18, E6, E19 |
| 7 | Tenant isolation (ICurrentUser only; no client tenant; 403 path / 404 body; repo scoping) | PASS | E2, E5, E16, E17 |
| 8 | Authorization (claim-backed; 401; viewer 403; view/create separation) | PASS | E2, E5, E13, E17 |
| 9 | API contract (89/118; 4 endpoints; no DELETE; extra=forbid; no version; schemas) | PASS | E13, E5, E17 |
| 10 | Refund→cancellation (guard conditionalized; 409 preserved; no distributed tx; retry-safe) | PASS | E2, E5, E16, E17 |
| 11 | Invoice invariants (RT-5; no REFUNDED status; no state machine) | PASS | E2, E5, E16, E17 |
| 12 | Payment invariants (A-5; rows/amounts/identity unchanged) | PASS | E5, E16, E17 |
| 13 | Domain/application/infrastructure (boundaries; UoW; repo abstraction; scoping; mapper; events) | PASS | E2, E12 |
| 14 | Events (single RefundRecorded; post-commit; none on reject; tenant payload; no speculation) | PASS | E2, E5, E16 |
| 15 | Migration (parent; additive; constraints; zero certified DDL; reversible) | PASS | E2, E14, E15 |
| 16 | Migration roundtrip (fresh PG: upgrade→verify→downgrade→verify→re-upgrade→verify→drop) | PASS | E15 |
| 17 | Live PostgreSQL smoke | PASS | E16 |
| 18 | Runtime smoke (uvicorn; surface; 401; auth probes) | PASS | E17 |
| 19 | Full test suite (exact counts) | PASS | E4 |
| 20 | 59 new tests (scope inspected) | PASS | E5 |
| 21 | Regression (Finance/BCMP-008/Identity 159; superset 281) | PASS | E6, E7 |
| 22 | Quality gates (ruff/mypy/compileall/configure_mappers; baseline attribution) | PASS | E8–E12 |
| 23 | OpenAPI (89/118; delta attribution; no unexpected ops) | PASS | E13, E19 |
| 24 | Alembic (single head; current==head; no untracked migration; no drift) | PASS | E14, E15, E19 |
| 25 | Zero-diff/scope audit | PASS | E19 |
| 26 | Governance (HEAD; zero commits; dev DB; scratch dropped) | PASS | E20 |
| 27 | Ledger/machine exclusion grep | PASS | E3 |

## 20. Findings

| ID | Area | Result | Evidence | Severity | Action |
|----|------|--------|----------|----------|--------|
| F-1 | ADR-040 §14 "canonical 92" vs per-role grants summing to 94 | INFO | E18 (29/57/8=94; 2×2 grants); ADR text arithmetic slip | INFO | none — semantic (both codes × both roles) honored; seed tests assert 94; documented in implementation report INFO-02 |
| F-2 | ADR-040 §20 OpenAPI estimate "+6 ops" vs actual +4 ops | INFO | E13 (89/118; delta = exactly the 4 ratified endpoints) | INFO | none — §20 labeled the figure an estimate "to be certified at implementation" |
| F-3 | Idempotency unique constraint added at implementation (ADR-040 §15/§16 deferred "to implementation evaluation") | INFO | E2, E15 (uq_refund_idempotency_per_tenant, documented rationale) | INFO | none — the ADR's delegated evaluation concluded in favor; stronger reading of A-7; role_permissions composite-PK precedent |
| F-4 | Refunds on non-ACTIVE contracts → 409 (ADR-040 §10 post-cancel NOT SUPPORTED; §13 lists 409 for cap/stale) | INFO | E2, E5 (test_refund_only_on_active_contracts_409) | INFO | none — lifecycle-violation 409 is the certified convention (cancel-twice 409); zero-refundable → 400 matches §9 exactly |
| F-5 | Runtime smoke provisions scratch test roles with the finance family | INFO | E18 (scratch-only roles) | INFO | none — throwaway DB artifacts, absent from canonical snapshot |
| F-6 | Smoke-script docstring invocation omits package path; scripts require `PYTHONPATH=.` from backend/ | INFO | E16/E17 runs; precedent smoke_classes_pg.py fails identically | INFO | none — pre-existing tooling convention across the certified smoke family; scripts pass with the standard invocation |

**No FAIL. No BLOCKING finding. No corrective chain required.**

## 21. Certification decision

Certification rules met: zero FAIL; all 27 mandatory gates PASS; ADR-040 compliant; migration safe (roundtrip proven); tenant isolation PASS; RBAC PASS; cancellation semantics PASS; Finance regression PASS.

> **BCMP-014 CERTIFIED**

Next: **STAGE-7** — implementation commit (BCMP-014 files) + governance commit (registers/ADR record). Stage-7 remains a separate authorized governance act.
