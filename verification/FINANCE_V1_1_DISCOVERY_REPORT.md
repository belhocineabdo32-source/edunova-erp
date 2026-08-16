# FINANCE V1.1 — PHASE 0 DISCOVERY REPORT
## Refunds / Customer Money on Cancellation

- **Authority:** BCMP Constitution v1.0 · ADR-035 (Finance re-anchor) · ADR-022-N4 · C9 deferral · ARCHITECTURE_HISTORY · certified Accounts Receivable implementation
- **Context:** POST-RELEASE ROADMAP DISCOVERY selected Finance v1.1; vehicle = BCMP Phase-0 Discovery
- **HEAD verified:** `de9cd3a` · PROJECT_STATUS 10.65.0 · full suite 2,416/0
- **Mode:** READ-ONLY. No code/tests/schema/migrations/API/ADR/registers/Constitution changes; no commits. Dev PG probed read-only (0 mutations; the 3 finance tables are empty, catalog-level evidence sufficient — no scratch DB needed).

---

## SECTION 1 — GOVERNANCE BASELINE

| Instrument | Finding (evidence) | Relevance |
|---|---|---|
| ADR-035 (ratified 2026-08-04) | Finance = **Accounts Receivable single BC** on the 3 live tables; lifecycle contract DRAFT/ACTIVE/COMPLETED/CANCELLED, invoice PENDING/PARTIALLY_PAID/PAID/CANCELLED, payment methods ×6; **no delete permissions; CANCELLED/PAID terminal**; "Boundary is frozen for the BCMP-008 lifecycle. Any future subdomain (cash management, **refunds**) requires **its own Discovery + ADR**" | Refund capability is a **ratified future subdomain**, gated on Discovery + ADR — this document is that Discovery |
| ADR-035 rejected list | Cash management/session accounting, **General Ledger**, **Accounting**, **Refund workflow**, payment requests, credit transfers, receipts, discounts, billing contacts, cash movements, allocations — island-only fiction (0 production artifacts) | "Refund workflow" rejected **now**, deferred **v1.1** — rejection is about absent production evidence, not an eternal ban |
| ADR-022-N4 (2026-07-29) | "Finance consumed events (Planned)" — **DEFERRED — documented v1.1** | Original deferral record; reason: no production Finance event consumers existed |
| C9 (ADR-035 conflict table) | "Enrollment cancellation → refund" — **DEFERRED (v1.1)**; C8 "Price snapshot for billing" DEFERRED (v1.1) | The named item for this discovery (R-02) |
| ARCHITECTURE_HISTORY §Future Milestones | "Deferred-by-rating (v1.1): refunds (ADR-035 C9 / ADR-022-N4), GroupPriceSet (ADR-030 R-7)…" | Official future-milestone record |
| Registers 10.65.0 / HANDOFF / CHANGELOG | NEXT = POST-RELEASE ROADMAP DECISION → Finance v1.1 Discovery; no further Finance constraints recorded | Prerequisite state: release pipeline complete (runbook/CI/seed), 0 release blockers |

**Original deferral:** refunds deferred because (a) zero production refund artifacts existed (island fiction), (b) no Finance event consumers at ADR-022-N4. **Prerequisite:** a production-aligned, certified AR implementation. **Current prerequisite state: SATISFIED** (BCMP-008 certified; 92 finance tests; live tables; stable API).

## SECTION 2 — CURRENT FINANCE BOUNDARY (certified BCMP-008 surface)

| Artifact | Class | Evidence |
|---|---|---|
| `infrastructure/persistence/finance/finance_tables.py` | A | 3 tables, additive tenant_id+version, enums verbatim, FKs, uq |
| `domains/finance/entities/{financial_contract,invoice,payment}.py` | A | aggregates 1:1 with live tables |
| `value_objects/{contract_status,invoice_status,payment_method}.py` | A | ratified lifecycles; methods ×6 |
| `events/` (6) | A | ContractCreated/Activated/Cancelled, InvoiceIssued/Settled, PaymentRecorded — tenant mandatory, post-commit |
| repos (domain interfaces + sqlalchemy infra) | A | scoped/commit-free/version-guarded/ConflictError, IReadRepository |
| `application/finance/` (3 commands, 7 queries, DTOs, handlers) | A | CreateContract/CancelContract/RecordPayment |
| `api/v1/finance.py` (10 endpoints) | A | permission-gated, ID-008A probes, error map 404/400/409 |
| `schemas/finance.py` | A | extra=forbid boundary |
| `enrollment_repository` (frozen reader) | D | READ-ONLY same-tenant parity probe (ADR-035 §6) |
| Tenant (ADR-027), Identity claims/permissions | B shared kernel | ambient ICurrentUser; permission snapshots |
| enrollments (Enrollment BC) | C other BC | reference-only FK identity anchor — Finance never writes |
| students/groups/levels/programs/academic-years/classes | C other BCs | zero Finance coupling (ADR-035 §11) |
| 4 finance test files + shared walk | E test-only | 92 tests (domain/application/infra/API) |

Classification result: **nothing F (unknown)** — the certified boundary is fully inventoried.

## SECTION 3 — LIVE DATABASE EVIDENCE (probed dev PG, read-only, 0 rows)

**financial_contracts:** id PK · school_id NN FK→schools · enrollment_id NN FK→enrollments (reference-only) · currency(10) NN · base_amount/discount_amount/registration_fee Numeric(12,2) NN · status contractstatus NN · created_at NN · tenant_id NN · version NN. Indexes: PK + ix_enrollment_id + ix_school_id + **ix_tenant_id**. **contractstatus** enum: DRAFT/ACTIVE/COMPLETED/CANCELLED.

**invoices:** id PK · school_id NN FK→schools · contract_id NN FK→financial_contracts · number(50) NN · due_date NN · amount Numeric(12,2) NN · balance Numeric(12,2) NN · status invoicestatus NN · created_at NN · tenant_id NN · version NN. **UNIQUE (contract_id, number)** `uq_invoice_number_per_contract` (live). Indexes: PK, uq, ix_contract_id, ix_school_id, **ix_tenant_id**. **invoicestatus** enum: PENDING/PARTIALLY_PAID/PAID/CANCELLED.

**payments:** id PK · school_id NN FK→schools · invoice_id NN FK→invoices · amount Numeric(12,2) NN · method paymentmethod NN · reference(100) NULL · paid_at NN · tenant_id NN · version NN. Indexes: PK, ix_invoice_id, ix_school_id, **ix_tenant_id**. **paymentmethod** enum: CASH/BANK_TRANSFER/CARD/ONLINE/WALLET/CHEQUE.

**Refund/cancellation columns or tables: NONE** (no refund*/credit*/ledger* in the 34-table public schema). Monetary fields Numeric(12,2) — deterministic decimal, no float. **No audit/actor columns** on any finance table (created_at only; actor is transient at request time via ICurrentUser). **No unique payment reference** — no idempotency constraint today.

## SECTION 4 — CURRENT MONEY FLOW (code + DB evidence)

```
CreateContract   → ACTIVE contract; invoice PENDING, amount = base−discount+fee, balance = amount
                   (INV-{id[:8]}; uq per contract; one invoice pair per contract; events post-commit)
RecordPayment    → apply_payment: amount<0 → 400; amount>balance → 400 (overpayment REJECTED)
                   balance −= amount; PARTIALLY_PAID | PAID exactly when balance==0 (InvoiceSettled)
                   Payment.create → INSERT payments row (write-once)
CancelContract   → guard: ANY payment on ANY invoice of the contract → 409 (delete guard)
                   ACTIVE → CANCELLED (TERMINAL); ContractCancelled event
```

Answers: **money becomes a financial fact when the payments row commits**; **payments are immutable** (insert+read only; no update command, no delete permission); **invoice totals cannot change** (amount fixed at issue; no mutating command); **paid invoices cannot be cancelled (no command) and their contract cannot be cancelled either (guard)**; **partial payments EXIST** (PARTIALLY_PAID; multiple payments per invoice supported by the balance model); **overpayments REJECTED 400**; **one payment = one invoice** (single invoice_id FK; no multi-invoice allocation); **no hidden refund behavior** (repo-wide grep: refund/credit/ledger appear only in docstrings/tests as rejected-vocabulary notes). UNKNOWN: none — behavior fully observable.
## SECTION 5 — R-02 DEEP ANALYSIS (customer money on cancellation of paid contracts)

| Scenario | Today's observable state | Business gap |
|---|---|---|
| 1. Unpaid contract cancel | WORKS (guard passes — 0 payment rows) | none (no money to return) |
| 2. Partial-paid cancel | **409** (any payment blocks cancel) | **GAP: client paid part; contract voided — money stranded** |
| 3. Full-paid cancel | **409** | **GAP: fully paid contract cannot be voided without a refund path** |
| 4. Overpaid cancel | N/A — overpayment impossible (400) | none |
| 5. Cancel after adjustment | N/A — no adjustment commands exist (amounts fixed at create) | none today; policy question for v1.1 (S16) |
| 6. Cancel after multiple payments | **409** (all payments block) | refund must cover the sum of all payments on the contract's invoices |
| 7. Cross-tenant cancel | impossible (tenant-by-construction + 403 probes) | none — refund inherits the same tenant model |

**TECHNICAL CAPABILITY gap:** a paid contract cannot transition to CANCELLED; no record type exists for money-return. Minimal closure = (i) a **refund fact** (new additive table referencing contract/invoice/payments) and (ii) a **cancel-guard amendment** (cancel allowed with payments IF a refund record covers the paid sums — new permissive path; the 409 behavior is retained whenever refunds are absent).

**BUSINESS POLICY (not technical; requires Board, feeds ADR-040):** refund amount rule (full vs partial; refundable = Σ payments on the contract's invoices), refund authorization rule (which permission/role), reason taxonomy, method-of-return constraint, invoice-status semantics after refund (invoice stays PAID + refund record vs new status), refund/cancellation ordering. None block the Discovery GO; all must be ratified in ADR-040 (ADR-035 R-ratification precedent).

## SECTION 6 — REFUND DOMAIN CONCEPT INVENTORY

| Concept | State |
|---|---|
| refund request | DOES NOT EXIST |
| refund authorization | DOES NOT EXIST |
| refund transaction | DOES NOT EXIST (no table/code/event) |
| refund amount | DOES NOT EXIST |
| refund reason | DOES NOT EXIST |
| refund status | DOES NOT EXIST (no refundstatus enum) |
| original payment reference | PARTIALLY EXISTS (payments.id existing; no refund table to point at it) |
| original invoice reference | EXISTS (invoices.id; payments.invoice_id pattern precedent) |
| cancellation reference | PARTIALLY EXISTS (ContractCancelled event; contract status CANCELLED; no refund linkage) |
| tenant | EXISTS (tenant_id mandatory — ADR-027 pattern) |
| actor | PARTIALLY EXISTS (ICurrentUser at request time; **never persisted** — no audit columns) |
| timestamps | EXISTS (created_at timezone-aware pattern) |
| idempotency | DOES NOT EXIST (no unique reference on payments; none possible for refunds without design) |

## SECTION 7 — FINANCIAL INVARIANTS

**Already enforced by certified architecture (aggregates + handlers + tests):**
- I-1 Tenant-by-construction (tenant_id NN; cross-tenant access 403 — ID-008A probes)
- I-2 Version guard: stale writes → ConflictError (repo standard; version never exposed)
- I-3 Payment ≤ invoice balance (400) — overpayment impossible
- I-4 Contract total = base − discount + fee ≥ 0 (400)
- I-5 One contract per enrollment (409)
- I-6 Cancel guard: any recorded payment → 409 (`test_cancel_blocked_when_paid_409`)
- I-7 Terminal states PAID/CANCELLED; no delete permissions exist
- I-8 Invoice number unique per contract (live DB unique)

**PROPOSED BUSINESS RULES (Board ratification required in ADR-040 — NOT requirements here):**
- P-1 Refund amount ≤ refundable = Σ payments on the contract's invoices (no cross-contract refunds without ratification)
- P-2 Refund references an existing financial fact (contract + invoice + payment reference-only FKs)
- P-3 No double-refund: refund records total ≤ refundable + idempotency key
- P-4 Immutable history: refunds never UPDATE/DELETE payment or invoice rows (write-only fact log)
- P-5 Auditability: refund rows carry tenant + timestamps (+actor if ADR ratifies an actor column); events post-commit
- P-6 Refund cannot cross a tenant boundary

## SECTION 8 — ACCOUNTING MODEL QUESTION

- **What was rejected (ADR-035):** cash management / session accounting, general ledger (`ledger_entries` never existed), accounting vocabulary, payment requests, credit transfers, receipts, discounts, billing contacts, cash movements, allocations — 0 production artifacts, island fiction.
- **What remains valid:** the AR pattern — additive tables, tenant-by-construction, zero-translation mappers, PG-verbatim status enums, guard-driven invariants, single-writer Finance ownership, event catalog discipline.
- **What must NOT be revived:** general ledger / double-entry books, cash sessions, credit transfers, payment requests, allocations — no production evidence for any.
- **Can refunds be an AR extension? YES.** Evidence: AR owns the money-in facts (payments); a refund is the money-out fact of the SAME AR book — ADR-035 explicitly anticipated refunds as a Finance subdomain requiring its own Discovery + ADR (not a new BC). The rejected machinery was cash-MANAGEMENT bookkeeping, not money-return recording.
- **General ledger required for v1.1? NO.** No double-entry demand in evidence; AR integrity is preserved by reference-only FKs + sum-constrained refunds (P-1). A GL would be needed only for a separate cash book — no evidence of that demand.
- Supporting evidence: ADR-035 rejected-list + §95; ARCHITECTURE_HISTORY L123/L368.

## SECTION 9 — BOUNDARY ANALYSIS

| Relationship | Classification |
|---|---|
| Contracts / Invoices / Payments | **OWNER** — Finance (single-writer of the 3 tables) |
| Refunds (proposed) | **OWNER** — Finance (AR subdomain; same single-writer discipline) |
| Enrollment | **IDENTITY-ONLY** (reference-only FK `enrollments.id`; same-tenant parity 404 probe; Finance never writes enrollments) |
| Students / Groups / Academic Years / Classes / Subjects | no coupling (ADR-035 §11; zero refs in finance code) |
| Identity | authorization + tenant claims (ambient ICurrentUser; permission snapshot) |
| Tenant / School | tenancy owner (ADR-027); school_id mirrors tenant_id (zero translation) |
| **Cancellation authority** | SPLIT by design: Enrollment BC owns enrollment cancellation (`Enrollment.cancel()` — certified, CANCELLED terminal); **Finance owns contract cancellation** (CancelContract). C9 couples them ONLY at policy level ("enrollment cancellation → refund") — v1.1 must decide whether enrollment-cancel triggers refund automatically (policy, likely future) or refunds are contract-driven (minimal v1.1). |

## SECTION 10 — TENANT / AUTHORIZATION

**Current (certified):** 6 permission codes seeded on super_admin + School Admin only (Teacher: none): `finance.contract_view/create/cancel`, `finance.invoice_view/create`, `finance.payment_view/record`. Every endpoint permission-gated via `require_permission`; tenant from `get_current_tenant` (Ambient ICurrentUser claims — TECH-003 snapshot); ownership probes: cross-tenant contract/invoice access → 403 (never 404, never data); missing → 404. Claim model: permission snapshot embedded in JWT at login/refresh/switch; `ICurrentUser.tenant_id` is the sole tenant source.

**Proposed v1.1 (NOT added — for ADR-040 to ratify):** refund family (e.g., `finance.refund_view` + `finance.refund_create`/`finance.refund_authorize`) would extend the seed matrix (idempotent seed convergence makes this additive; canonical count 90 → 90 + N). Separation is explicit: existing authorization is unchanged; refund authorization is a ratification decision (who may initiate vs authorize — e.g., single permission to start; optional second permission for authorization if the two-step policy is ratified).

## SECTION 11 — API / APPLICATION SURFACE

**Current routes (10 endpoints):** GET+POST `/finance/contracts` · GET `/finance/contracts/{id}` · POST `/finance/contracts/{id}/cancel` · GET `/finance/enrollments/{enrollment_id}/contract` · GET `/finance/invoices` · GET `/finance/invoices/{id}` · GET `/finance/contracts/{id}/invoices` · POST `/finance/invoices/{id}/payments` · GET `/finance/invoices/{id}/payments`.

**Current commands:** CreateContract, CancelContract, RecordPayment. **Queries (7):** contract by id/by enrollment, list contracts, invoice by id/list/by contract, payments by invoice.

**Minimal refund surface (candidate shape for ADR — NOT implemented):** POST `/finance/contracts/{id}/refunds` (create refund fact; references invoice/payment ids or falls back to contract-scoped payments), GET `/finance/contracts/{id}/refunds`, GET `/finance/invoices/{id}/refunds`, optional GET `/finance/refunds/{id}` — plus the CancelContract guard amendment (permissive path when refunds cover paid sums). No changes to existing routes; 85/114 OpenAPI would grow additively.

## SECTION 12 — MIGRATION RISK

| Question | Evidence-based answer |
|---|---|
| New table required? | YES — one additive `refunds` table (candidate columns: id PK, school_id, contract_id FK, invoice_id FK, payment_id FK (nullable if contract-scoped), amount Numeric(12,2), method, reason, status, created_at, tenant_id NN, version) — shape is ADR-040's to ratify |
| New columns on existing tables? | NO (existing 3 tables untouched — 0 backfill, 0 FK impact) |
| New enum? | Candidate: `refundstatus` PG enum (additive; greenfield-enum precedent `assessmentstatus` bcmp006) — ratification decision |
| Backfill? | NONE (0 rows) |
| FK impact? | NONE on existing; new FKs point at existing rows (reference-only, same-tenant) |
| Unique constraints? | proposed: no double-refund guard at app level (P-3) + optional idempotency key column (not DB-unique necessarily) |
| Tenant index? | ix_refunds_tenant_id (pattern) |
| Versioning? | version column + version-guarded repo (standard) |
| Single Alembic head? | yes — additive chain onto `a98ef970128f`; sqlite-chain parity + PG roundtrip gates standard |
| Rollback? | downgrade drops only the new table/enum (no data risk) |

**Overall migration risk: LOW-MEDIUM (additive-only, no existing-data touch).**

## SECTION 13 — BACKWARD COMPATIBILITY

- Existing 10 endpoints, DTOs, permissions, error map: **unchanged** — refunds add new routes only (OpenAPI additive).
- Existing CancelContract: **409 semantics preserved** for contracts without refunds; the new permissive path triggers only when ratified refund records exist (behavioral extension, not modification).
- Invoice/payment behavior: **untouched** — payments remain write-once; balances unchanged; PAID terminal unchanged; invoice-status-after-refund is the only semantics question and it defaults to "invoice unchanged + refund record" (no re-opening), preserving all existing contract/test expectations.
- Certified regression surface: BCMP-008 vertical = 92 finance tests (domain/application/infra/API) + shared walk + full suite 2,416; F3 authorization rows; OpenAPI measurement discipline; frozen reader `enrollment_repository` untouched (still read-only probe).
- Consumers: no internal consumers of finance beyond the API (no services import finance) — additive surface has zero coupling risk.

## SECTION 14 — RISK REGISTER

| ID | Finding | Evidence | Severity | Impact | Disposition |
|---|---|---|---|---|---|
| R-01 | Refund policy undefined (amount rule/authorization/ordering) | no policy artifact; scenarios S5 | MEDIUM | ADR-040 cannot ratify behavior without a policy decision | Board decision list (S16) feeds ADR-040; not a discovery blocker |
| R-02 | Cancellation/refund ownership split (Enrollment vs Finance) | S9 split-by-design; C9 wording | MEDIUM | ambiguous trigger if C9 read as enrollment-driven | v1.1 = contract-driven refunds; enrollment-triggered auto-refund = DEFERRED |
| R-03 | Partial-payment semantics | PARTIALLY_PAID exists; guard blocks cancel | MEDIUM | partial refunds need refundable/refunded accounting per invoice | rule P-1 (Σ payments) covers; exact per-invoice math = ADR decision |
| R-04 | Payment immutability | write-once payments; no update path | LOW | tempting "reverse payment" design | MUST NOT revive reversal; refunds are new facts (P-4) |
| R-05 | Overpayment semantics | overpayment rejected 400 | INFO | none — closed by I-3 | carry into ADR as invariant restatement |
| R-06 | Authorization (new refund permissions) | 6 codes today; no refund codes | MEDIUM | unauthorized refunds = money risk | seed family extension ratified in ADR; claimant model unchanged |
| R-07 | Idempotency | no unique reference anywhere | MEDIUM | double-submit → double refund | idempotency key column + P-3; tested |
| R-08 | Tenant isolation | tenant-by-construction + 403 probes certified | LOW | refund leaking tenants | same pattern; P-6 + probes + tests |
| R-09 | Migration/data history | 0 rows; additive-only | LOW | legacy data absent — no backfill risk | single-head additive table/enum; roundtrip gates |
| R-10 | Accounting/ledger scope creep | C9 rejection record | MEDIUM | v1.1 ballooning into GL | NON-GOAL explicit (S17); Discovery evidence must be re-verified before any ledger vocabulary |

**Blocking/high unconditional: 0.**

## SECTION 15 — DECISION MATRIX

| Criterion | A — Minimal AR Refund Extension | B — New Refund BC | C — Full Ledger/Double-Entry | D — Defer v1.1 |
|---|---|---|---|---|
| DDD alignment | HIGH (AR subdomain; same aggregates family) | LOW-MEDIUM (artificial split — refunds share all money facts) | LOW (invented book) | N/A |
| Clean Architecture | HIGH (existing layers pattern) | LOW (new BC needs own app/infra/API) | LOW | N/A |
| Migration risk | MEDIUM (one additive table/enum) | MEDIUM-HIGH (new tables + cross-BC commands) | HIGH | NONE |
| Backward compatibility | HIGH (additive routes; 409+permissive path) | MEDIUM (cross-BC coupling risk) | HIGH risk | NONE |
| Financial integrity | HIGH (P-1..P-6, write-once facts) | MEDIUM (split ownership of facts) | MEDIUM (untested machinery) | unchanged |
| Tenant compatibility | HIGH (inherits pattern) | MEDIUM | HIGH (new tenant books) | N/A |
| Identity compatibility | HIGH (claim model unchanged) | MEDIUM (new permissions set) | HIGH | N/A |
| Operational simplicity | HIGH | LOW | LOW | N/A |
| Auditability | HIGH (fact log + events) | MEDIUM | HIGH but unproven | N/A |
| Future scalability | HIGH (ledger can be added later if evidence appears) | MEDIUM | MEDIUM | LOW (gap persists) |
| Evidence weight | ADR-035 "own Discovery + ADR" subdomain; AR owns money facts | no evidence for a separate BC | directly contradicts ADR-035 rejection | contradicts official deferral+roadmap |

**Preferred: OPTION A — Minimal AR Refund Extension** (evidence: refunds are money-out fact

## SECTION 16 — MINIMAL V1.1 SCOPE (candidate, ratification by ADR-040)

**IN-SCOPE (candidate):** refund fact record (additive table; tenant/contract/invoice/payment refs; amount ≤ refundable P-1; reason; status); refund commands (create; optional authorize) + queries/list; refund events (post-commit, tenant mandatory); cancel-guard amendment (cancel with payments allowed when refunds cover paid sums — 409 otherwise); seed permission family extension; idempotency key; version guard; same-tenant probes; refundstatus enum if ratified; contract-driven only (C9 enrollment-trigger deferred).

**OUT-OF-SCOPE:** ledger/GL, cash sessions, credit transfers, receipts, discounts, billing contacts, allocations, invoice re-opening, payment reversal, Finance-wide rewrite, API changes to existing routes.

**DEFERRED:** enrollment-cancellation-triggered auto-refunds; partial-refund policy engine; method-of-return automation; price snapshot (C8); GroupPriceSet (ADR-030 R-7).

**UNKNOWN / REQUIRES BUSINESS DECISION (Board list for ADR-040):** (1) refund amount rule — full-paid-only vs any partial; (2) authorization — single permission vs two-step (initiate/authorize); (3) reason taxonomy mandatory?; (4) method-of-return constraint; (5) invoice status after refund (recommended: invoice unchanged + refund record); (6) refund/cancel ordering (recommended: refund first, then cancel — or single ratified command cycle).

## SECTION 17 — NON-GOALS (unless new evidence)

General ledger · double-entry books · cash sessions · payment requests · credit transfers · receipts · discounts · billing contacts · cash movements · allocations · invoice/payment rewriting · Finance-wide rewrite · unrelated pricing redesign · GroupPriceSet (ADR-030 R-7) · price snapshot (C8) · Teacher BC · Scheduling · Workflow · Universal Person. Reviving ANY rejected vocabulary requires fresh production evidence re-verified in Discovery (R-10).

## SECTION 18 — TESTING / CERTIFICATION IMPACT (estimate for ADR-040)

Future certification surface layers expected (none created now): domain — refund aggregate/invariants (P-1..P-6, lifecycle); application — commands, guard amendment, validation, idempotency; infrastructure — mapper/repo roundtrip; API — new routes, permissions, ownership probes 403/404; migration — sqlite chain parity + PG upgrade/downgrade roundtrip on throwaway DB; live PG smoke — refund + cancel-with-refund + stale-ConflictError + tenant isolation; regression — 92 finance vertical + full suite 2,416 + F3 auth rows; OpenAPI measurement (85/114 → additive). Baseline estimate at implementation: 2,416 + N (N ≈ 25–40 focused tests by BCMP-008 precedent 92/2,020 ratio).

## SECTION 19 — GO / STOP GATE

**DECISION: GO.**

Finance v1.1 Refunds is sufficiently understood to proceed to ADR design:
- Certified AR boundary fully inventoried (S2); money flow fully traceable (S4); R-02 gap precisely characterized (S5) — it is a guard+record gap, not an architecture gap;
- Refund concepts map cleanly onto existing patterns (S6 — tenant/timestamps/version exist; request/status/amount are additive);
- Invariants split correctly into certified (I-1..I-8) vs proposed (P-1..P-6) (S7);
- Accounting model question answered with evidence: AR extension, NO ledger required (S8);
- Migration additive-only (S12); backward compatibility preserved (S13); risks registerable, none unconditional-high (S14);
- Option A selected on evidence (S15).

The six business-policy questions (S16 board list) are REQUIRED inputs to ADR-040 but do not block GO — ADR-040 is exactly the instrument that ratifies them (ADR-035 R-1…R-10 precedent). They are not architecture blockers: safe defaults exist (full-amount refundable = Σ payments; single permission; invoice unchanged; refund-before-cancel), each verifiable at implementation.

## SECTION 20 — FINAL RECOMMENDATION

**Governance sequence (if this decision is accepted):**
Phase-0 Discovery (this report) → **ADR-040 "Finance v1.1 — Refunds (AR extension)"** → ARB approval (Constitution §12: Decision Matrix → ADR → ARB) → implementation (additive migration + refund surface + guard amendment; BCMP-cycle discipline, zero commits pre-certification) → independent certification (BCMP-008R-style re-executed gates; financial invariant + idempotency + tenant tests) → Stage-7 two-commit (feat + docs).

**Feeds into ADR-040:** S3 table catalog evidence, S5 scenario matrix, S7 invariants (I + P), S9 ownership map, S10 authorization delta, S11 surface shape, S12 migration shape, S16 scope + six Board decisions, S16/S17 scope/non-goal fences, S18 certification plan.

No ADR created by this discovery. No registers touched. No commits.

---

# FINAL OUTPUT

FINANCE V1.1 — PHASE 0 DISCOVERY

Current Finance boundary: Accounts Receivable single BC (BCMP-008/ADR-035) — 3 aggregates/tables (financial_contracts, invoices, payments), 3 commands, 7 queries, 10 endpoints, 6 permission codes, tenant-by-construction + version guards, zero delete surface; bootstrapped by frozen reader (enrollments parity 404)

Current money flow: CreateContract (ACTIVE + invoice PENDING, amount = base−discount+fee, balance = amount) → RecordPayment (≤ balance, PARTIALLY_PAID/PAID at 0, write-once immutable payments) → CancelContract (409 whenever ANY payment exists; ACTIVE→CANCELLED terminal)

Refund capability: ABSENT (no table/code/event/column; grep clean; only rejected-vocabulary notes)

R-02 status: real, precisely characterized gap — paid contracts cannot be cancelled (guard) and no money-return record exists; technical closure = additive refund fact + cancel-guard amendment; business policy components listed for Board (S16)

Finance blockers: 0

Risk count: 10 (R-01..R-10; 0 unconditional-high, 0 blocking)

Preferred option: A — Minimal AR Refund Extension (evidence-based; no ledger/double-entry)

Recommended scope: additive refunds table + refund commands/queries/events + cancel-guard permissive path + seed permission extension + idempotency; contract-driven; invoice/payment immutability preserved

Governance vehicle: BCMP Phase-0 → ADR-040 (refunds AR extension) → ARB approval → implementation → certification → Stage-7

Decision: GO

Final Verdict:

✓ FINANCE V1.1 PHASE 0 DISCOVERY COMPLETE

Nothing implemented.
No ADR created.
No governance registers modified.
No commits.
