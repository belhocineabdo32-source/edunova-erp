# ADR-040 — Finance v1.1 Refunds AR Extension

| | |
|---|---|
| **Status** | **APPROVED → FROZEN — 2026-08-10** (drafted PROPOSED; APPROVED WITH RATIFICATION ITEMS 2026-08-10; **RT-1…RT-6 CONFIRMED by the ARB ratification review** — `verification/ADR_040_RATIFICATION_REVIEW.md`; ARB decision recorded in §26) |
| **Date** | 2026-08-10 |
| **Governing** | BCMP Constitution v1.0 (FROZEN) — §12 chain (Decision Matrix → ADR → ARB); ADR-035 (Finance = Accounts Receivable single BC; "any future subdomain (cash management, **refunds**) requires **its own Discovery + ADR**"); ADR-022-N4 + C9 (refunds DEFERRED v1.1 — lifted here); ADR-027 (tenancy); ADR-028 §9/§12 (tenant-scoped repos, additive-only schema); ARCHITECTURE_HISTORY §Future Milestones |
| **Sequence** | ADR-039 → ADR-040 (15 → **16 APPROVED**) |
| **Precedes** | Finance v1.1 Refunds implementation — **ELIGIBLE for a separate authorization decision since 2026-08-10; NOT AUTHORIZED** (RT-1…RT-6 CONFIRMED; separate Board implementation authorization still required) |
| **Type** | Domain Extension (A-additive: one new table + optional enum; **zero changes** to the 3 certified tables financial_contracts/invoices/payments) |

**Mode: GOVERNANCE ONLY.** No code, no schema changes, no migrations, no API changes, no seed changes, no CI/deployment changes, no commits. Decisions justified by the authoritative Phase-0 input — `verification/FINANCE_V1_1_DISCOVERY_REPORT.md` (live PG catalog probes, certified BCMP-008 aggregate/handler/router/test reads, ADR-035 rejected-list, ADR-022-N4/C9 records) — plus ADR-035, ADR-022/ADR-022-N4, BCMP Constitution v1.0, ARCHITECTURE_HISTORY.md, the registers (PROJECT_STATUS 10.65.0 / HANDOFF / CHANGELOG), and the certified BCMP-008 implementation (92-test finance vertical re-run green). Unsupported points are explicitly marked **UNKNOWN / BOARD DECISION REQUIRED** and collected as ratification items RT-1…RT-6. Nothing is fabricated.

---

## 1. Context

Finance is the certified **Accounts Receivable single BC** (BCMP-008, ADR-035): `financial_contracts` → `invoices` → `payments` (3 live tables, 0 rows dev; enums contractstatus/invoicestatus/paymentmethod verbatim from PG; tenant_id + version additive; FKs reference-only; `uq_invoice_number_per_contract` live). Certified surface: **3 commands** (CreateContract, CancelContract, RecordPayment), **7 queries**, **10 endpoints**, **6 permission codes** (`finance.contract_view/create/cancel`, `finance.invoice_view/create`, `finance.payment_view/record`), tenant-by-construction with ID-008A ownership probes (cross-tenant 403), version-guarded repos (ConflictError), **zero delete surface** (CANCELLED/PAID terminal).

Current money flow (verified code + tests): CreateContract lands ACTIVE and issues the PENDING invoice pair (amount = base − discount + fee; balance = amount); RecordPayment applies amount ≤ balance (overpayment 400), balance decreases, status PARTIALLY_PAID → PAID exactly at balance == 0 (InvoiceSettled); payments are **write-once immutable facts** (insert-only; no update command, no delete permission); CancelContract is **blocked with 409 whenever ANY payment exists** on the contract's invoices (certified delete guard — `test_cancel_blocked_when_paid_409`); ACTIVE → CANCELLED is terminal. **Refund capability is ABSENT** (no table, no column, no code, no event; repo-wide grep: refund/credit/ledger vocabulary exists only in rejected-vocabulary docstrings).

## 2. Problem Statement

**A paid or partially paid contract cannot be cancelled** — the certified guard blocks CANCELLED whenever a payment row exists — **and no financial fact exists that represents money returned to the customer**. When a contract ends with money received, the funds are stranded: the contract must remain ACTIVE (reporting false) or the payment history must be bypassed (impossible under the guard). This is the R-02 gap characterized by the Phase-0 Discovery (scenario matrix: unpaid-cancel works; partial/full-paid cancel 409; overpayment impossible; cross-tenant impossible).

The problem is **NOT**: a general accounting rewrite, a general ledger problem, a cash-management platform, a Finance rewrite, or a payment-processing integration. It is a **missing AR financial fact (money returned) plus a conditionalized cancellation guard**.

## 3. Decision

**Ratify OPTION A — Minimal Accounts Receivable Refund Extension** (Phase-0 Decision Matrix winner; evidence: refunds are money-out facts of the same AR book; ADR-035 anticipated refunds as a Finance subdomain requiring Discovery + ADR; the rejected machinery was cash-management/ledger bookkeeping, not money-return recording; zero production evidence for options B/C/D).

- Refunds remain **inside the existing Accounts Receivable boundary** — Finance owns the refund fact.
- **DO NOT create**: a standalone Finance/Refund BC, a general ledger, a double-entry ledger, a cash-management subsystem, a payment gateway.
- The extension **must be additive**: one new table (+ optional enum), zero changes to certified tables, zero changes to certified commands/endpoints/permissions.
- The certified cancellation guard does not disappear — it becomes **conditional on ratified refund records** (§10).

## 4. Boundary

Finance / Accounts Receivable **owns** (single-writer, AR subdomain): the refund financial fact, refund amount, refund status, refund references, refund audit data, refund idempotency. Existing contract/invoice/payment aggregates remain owners of their existing facts — **no ownership drift** (certified BCs keep their writers; Finance remains the only writer of its own tables). Refunds must **reference existing financial facts** (contract_id/invoice_id/payment_id reference-only FKs, same-tenant). **Historical payment and invoice records are never rewritten, never deleted; invoice totals never change** (certified immutability preserved).

## 5. R-02 Gap Closure Shape

Technical closure = (i) a **refund fact** record per §7, and (ii) the **cancel-guard amendment** (§10): CancelContract remains 409 with payments **unless** ratified refund records cover all payments on the contract's invoices. Business-policy components are the six decisions in §6 — none fabricated; each ratified at a v1.1 default with an explicit ratification requirement; each marked **UNKNOWN / BOARD DECISION REQUIRED** where repository evidence does not resolve it.

## 6. Board Decisions — SIX, mandatory

### Decision 1 — Refund Amount Rule

- **Question:** what amount may a refund record carry?
- **Options:** A refund up to total payments on the contract's invoices; B refund up to a differently derived refundable balance; C policy-defined amount (partial/deduction/fees); D other evidence-supported rule.
- **Recommended:** **A — refund ≤ total payments recorded against the contract's invoices** ("refundable"). This is both the **technical maximum** (evidence: payments ≤ invoice balance chain; overpayment rejected 400; a refund greater than total received would create money from nothing, violating auditable-facts discipline) and the v1.1 **default business amount** (full return of received money when the contract is voided — the minimal reading of C9 "cancellation → refund").
- **Rationale:** the cap is forced by the architecture (no overpayment anywhere; Numeric(12,2) determinism). Full-refund default is the only scope with repository support; no services-consumed/deduction/cancellation-fee policy artifact exists anywhere.
- **Consequences:** partial refunds (> 0 but < refundable) are **architecturally representable** (the cap is a maximum, not an equality) but any partial-refund POLICY engine is v1.1 out-of-scope; per-invoice granularity keeps the math auditable.
- **Ratification requirement:** **RT-1 — Board confirms v1.1 = full refund ≤ refundable with per-invoice granularity; partial/deduction policies deferred** (UNKNOWN / BOARD DECISION REQUIRED otherwise).

### Decision 2 — Authorization Shape

- **Question:** does v1.1 require request/approval separation or a single authorized operation?
- **Options:** single authorized operation (create = record); two-step request/approval; three-step request/approval/execution.
- **Recommended:** **single authorized operation** — CreateRefund is the authorized act (permission-gated like RecordPayment).
- **Rationale:** evidence — zero approval/workflow machinery exists anywhere in th
e certified platform (no two-step command in any BC; approval concepts absent from Identity/RBAC; the rejected Workflow island confirms no ratified approval engine). Two-step would invent infrastructure without evidence (rejected-pattern risk).
- **Consequences:** refund status machine is minimal; audit actor = the creating principal (see §7 actor field); a future two-step policy needs a separate ratification.
- **Ratification requirement:** **RT-2 — Board confirms single-step authorization for v1.1** (no second approver); organization-level approval requirements are UNKNOWN / BOARD DECISION REQUIRED otherwise.

### Decision 3 — Reason Taxonomy

- **Question:** are refund reasons free text, controlled codes, or code + optional note?
- **Options:** free text; controlled code list; code + optional note.
- **Recommended:** **required free text** (single field).
- **Rationale:** evidence — the only certified reason precedent is `Enrollment.cancel(reason: str = "")` (free text); no controlled reason vocabulary exists anywhere; an uncontrolled enum without evidence is explicitly prohibited (ADR-035 vocabulary-freeze discipline — enums are ratified verbatim from live PG or not introduced).
- **Consequences:** searchable strings; no taxonomy governance burden in v1.1; a controlled taxonomy can be added later as a ratified extension (code column + note).
- **Ratification requirement:** **RT-3 — Board confirms free-text reason (required) for v1.1**; a mandated controlled taxonomy is UNKNOWN / BOARD DECISION REQUIRED otherwise (DEFERRED extension).

### Decision 4 — Method of Return

- **Question:** does the system record original payment method / selected return method / external reference, and does it execute money movement?
- **Recommended:** **REFUND RECORDING ONLY** — record data (original payment method derivable from referenced payments; optional selected return method token; optional external transaction reference); **NO actual money transfer in v1.1**.
- **Rationale:** evidence — EduNova is not a payment processor: no payment gateway, no processor integration, no execution machinery exists anywhere (payments are recorded facts with method + reference and `paid_at`; nothing transmits money). Treating refunds as recordings matches every certified payment fact. Executing transfers would fabricate a payment-processor capability (contradicts ADR-035 machine rejection).
- **Consequences:** the refund row is the money-return fact; actual disbursement happens outside the system (ops); a future processor integration requires its own ADR.
- **Ratification requirement:** **RT-4 — Board confirms recording-only returns in v1.1**; any requirement to execute transfers is UNKNOWN / BOARD DECISION REQUIRED (separate ADR).

### Decision 5 — Invoice Status After Refund

- **Question:** what happens to the invoice's status when a refund is recorded?
- **Options:** unchanged; partially_refunded; refunded; cancelled; new status machine.
- **Recommended:** **UNCHANGED** — the invoice remains PENDING/PARTIALLY_PAID/PAID as its own facts dictate; refunds are separate facts referencing it.
- **Rationale:** evidence — the invoice status machine is ratified verbatim from live PG (invoicestatus PENDING/PARTIALLY_PAID/PAID/CANCELLED); no refunded state exists in PG or code; ADR-035 discipline prohibits inventing a status machine without evidence. Immutability: invoice balance reflects money IN; refunds reflect money OUT — orthogonal books in one AR context; auditability preserved via refund rows + events.
- **Consequences:** reporting must combine invoice balances and refund totals; no invoice re-opening is ever possible (certified terminal PAID); a future visible refunded-state requires PG enum amendment via a new ADR.
- **Ratification requirement:** **RT-5 — Board confirms invoice status unchanged (refund as separate fact)**; a required refunded-state is UNKNOWN / BOARD DECISION REQUIRED (enum amendment via ADR).

### Decision 6 — Refund / Cancellation Ordering

- **Question:** what invariant orders CancelContract and refunds?
- **Options:** A refund then cancellation; B cancellation then refund; C atomic business operation; D refund as fully independent fact (no ordering).
- **Recommended:** **A — refund first, then cancellation** (two ratified commands; no new compound command).
- **Rationale:** evidence — CancelContract is a standalone certified command; conditionalizing its guard (409 unless refunds cover payments) is the minimal amendment; an atomic compound operation would redesign the certified command surface (rejected: no evidence); ordering B would require refunds against CANCELLED contracts (new state interplay beyond evidence); D breaks the guard invariant (a paid contract could never cancel).
- **Consequences:** cancellation is only reachable with payments when refund records cover them — no inconsistent state (a CANCELLED contract has zero net open money: either 0 payments, or payments fully covered by refunds); post-cancellation refund creation is NOT SUPPORTED in v1.1 (documented ordering consequence).
- **Ratification requirement:** **RT-6 — Board confirms refund-then-cancel two-step ordering for v1.1**; a required cancel-then-refund or atomic path is UNKNOWN / BOARD DECISION REQUIRED (separate ratification).

## 7. Domain Model (conceptual Refund aggregate — no implementation)

Candidate fields with classification (evidence: existing finance entities, PG patterns):

| Field | Classification | Evidence/note |
|---|---|---|
| id (uuid string) | REQUIRED | aggregate identifier pattern |
| tenant_id | REQUIRED | tenant-by-construction (ADR-027) |
| contract_id | REQUIRED | reference-only FK → financial_contracts (same-tenant) |
| invoice_id | REQUIRED | reference-only FK → invoices — per-invoice granularity (auditable math, D1 consequence) |
| payment_id | OPTIONAL (nullable) | reference to the specific payment where one exists; null when invoice-scoped (multiple payments) |
| amount Numeric(12,2) | REQUIRED | refund ≤ refundable (D1); positive |
| reason (str) | REQUIRED | free text (D3) |
| status | REQUIRED (minimal) | single ratified token (e.g., RECORDED); any multi-state machine DEFERRED (D2 single-step) |
| method/reference | OPTIONAL | data-only return method + external reference (D4) |
| idempotency_key | REQUIRED | no idempotency exists on certified tables (R-07); refunds are money — duplicates must fail |
| actor (created_by) | BOARD DECISION | no certified table persists an actor column — RT-2 consequence; default DEFERRED (events carry actor transiently) |
| created_at | REQUIRED | server default (certified pattern) |
| version | REQUIRED | optimistic concurrency (certified pattern) |

## 8. Domain Invariants

Ranked by type:

**ARCHITECTURAL (ratified here; implementation-mandatory):**
1. refund amount > 0 (A-1)
2. refund cannot exceed the refundable amount for its invoice (Σ refunds ≤ Σ payments of that invoice) (A-2)
3. refund belongs to the same tenant as every referenced financial fact (A-3)
4. refund references existing financial facts (contract/invoice must exist, same-tenant) (A-4)
5. payment history immutable — no update/delete ever (A-5)
6. invoice history immutable — status/amounts never rewritten (A-6)
7. repeated refund request cannot double-refund — cumulative invariant A-2 + idempotency key (A-7)
8. stale update must fail — version guard (A-8)
9. refund remains auditable — creator event, created_at, amount, references, reason (A-9)
10. refund cannot silently create money — total refunds ≤ total payments per contract (A-10) — the "no money from nothing" invariant

**BUSINESS POLICY (ratified as v1.1 defaults via the six decisions — see RT-1…RT-6):**
- full-refund default amount (D1); single-step authorization (D2); free-text reason (D3); recording-only (D4); invoice status unchanged (D5); refund-then-cancel ordering (D6).

## 9. Partial / Full Refunds — explicit matrix

- **Zero-payment contract:** refund NOT SUPPORTED — refundable = 0; the contract cancels without any refund (existing behavior unchanged).
- **Partial payment:** refunds supported up to Σ payments (per-invoice); refund < total → contract still guarded (409) until refunds cover payments.
- **Full payment:** refunds supported up to Σ payments; full coverage → cancel proceeds.
- **Multiple payments:** refund records per invoice (optionally per payment); cumulative ≤ Σ payments of that invoice.
- **Repeated refunds:** allowed only while cumulative < refundable; final refund may equal exactly the remaining refundable.
- **Refund == total refundable:** supported — terminal financial state (A-10 holds at 0 remainder).
- **Refund > refundable:** prevented (400) — A-2.
- **Overpayment:** NOT SUPPORTED / OUT OF SCOPE — architecture rejects overpayment entirely (certified I-3); no invented semantics.

## 10. Cancellation Interaction — guard conditionalization

- **Where no refund policy exists (no ratified refund records):** CancelContract keeps the certified behavior — 409 whenever ANY payment exists. Preserved verbatim; no behavior change before the refund capability ships.
- **With ratified refund records:** the guard becomes conditional — cancel is permitted when the contract has 0 payments **OR** refund records cover all payments on its invoices (Σ refunds ≥ Σ payments). The 409 stays for every other state.
- **Ordering (D6):** refunds must exist BEFORE cancellation; after CANCELLED, refund creation is NOT SUPPORTED in v1.1 (ordering consequence; no new state interplay).
- **Contract aggregate design:** NO redesign of the certified contract aggregate — the amended guard is evaluated in the application layer from both facts (payments + refunds); `ContractCancelled` event and CANCELLED terminal semantics unchanged.

## 11. Application Layer — conceptual commands/queries (no handlers)

Following the certified pattern Load → Execute → Save → Dispatch (version-guarded transaction, post-commit tenant-aware event dispatch):

- **CreateRefund** — the single authorized refund command (D2): input = invoice_id, amount, reason, idempotency_key, optional method/reference; validates A-1…A-4, A-7, A-8, A-10; inserts the refund fact; dispatches RefundRecorded. (No separate approve/execute commands — ratified out by D2/RT-2.)
- **GetRefund(refund_id)** — single aggregate query (view).
- **ListRefundsByContract(contract_id)** / **ListRefundsByInvoice(invoice_id)** — collection queries (view); used by the guarded cancel path and reporting.
- No write handlers specified in this ADR — implementation follows the certified Finance handler pattern.

## 12. Events

Exactly **one new business event** (no CRUD symmetry):

- **RefundRecorded** — business reason: money returned to the customer is a financially significant fact (audit consumers, reporting, cancellation-guard visibility). Tenant-aware, post-commit, catalog-only — identical discipline to certified finance events (ContractCreated/Cancelled, InvoiceIssued/Settled, PaymentRecorded).

Explicitly NOT created: RefundApproved, RefundCompleted (two-step machinery is ratified out — D2; events exist only for ratified business moments). CancelContract's existing ContractCancelled event is unchanged; the guard amendment is application logic, not an event.

## 13. API Surface (conceptual — not implemented)

| Endpoint (candidate) | Semantics |
|---|---|
| POST /finance/refunds (body: invoice_id, amount, reason, idempotency_key, method?, external_reference?) | 201 + refund; 400 amount/validation; 404 references unknown; 403 cross-tenant/ownership; 409 cumulative-cap or stale conflict; idempotency-key replay → 200 same record |
| GET /finance/refunds/{refund_id} | 200; 404; tenant-scoped |
| GET /finance/contracts/{contract_id}/refunds | 200 list |
| GET /finance/invoices/{invoice_id}/refunds | 200 list |

- **HTTP semantics:** standard REST on the existing v1 router; errors mirror certified finance codes (400/403/404/409).
- **Tenant isolation:** tenant derived exclusively from the caller (ICurrentUser.tenant_id); cross-tenant references fail 403 per ID-008A ownership-probe pattern — no client-supplied ownership.
- **Authorization failures:** 401 unauthenticated, 403 lacking `finance.refund_create`/`finance.refund_view`.
- **Stale version behavior:** 409 ConflictError via the version-guarded repository (internal version column per certified pattern — internal version fields are NOT exposed in responses, matching existing finance API discipline).
- **Duplicate/idempotency:** idempotency_key replay returns the existing record; double-submission without key hits the A-2 cumulative cap (409).

## 14. Authorization — Identity Capability platform

- **Reuse** the Identity Capability/RBAC snapshot platform — permission-code ledger, seed families, role matrix — unchanged.
- **New codes (ratified here; required, since refunds are blind to all six existing finance codes):** `finance.refund_view` (VIEW) and `finance.refund_create` (CREATE). Bounds: VIEW/CREATE only.
- **APPROVE / EXECUTE:** NOT in v1.1 (D2 single-step; no code invention without ratification).
- **Seed families:** both codes granted to `super_admin` and `School Admin` (evidence: finance family is seeded on both in the canonical snapshot — 27/55/8 = 90; adding 2 codes → canonical 92 on the identity platform). Teacher: unchanged (8). No new roles.
- Board ratification of the codes themselves is part of this ADR's approval; the seed delta executes only at implementation.

## 15. Persistence / Migration — candidate refunds table (not created)

- **Decision: additive migration only** — one new table `refunds` (+ optional enum if implementation ratifies a status token column); zero DDL on the 3 certified tables; single Alembic head appended to `a98ef970128f`; legacy data migration: **NONE** (0-row tables; no evidence of any transformation need).
- Candidate columns per §7; requirements: tenant_id NOT NULL (indexed — `ix_refunds_tenant_id`, mirrors certified pattern); version NOT NULL (server default pattern); FK strategy: reference-only FKs → financial_contracts/invoices (payments optional) — Finance is the sole writer; indexes: tenant + contract, tenant + invoice; uniqueness/idempotency: idempotency key enforced in application with unique composite `(tenant_id, idempotency_key)` evaluated at implementation — **no unique constraint is ratified without implementation evidence** (ADR-035 §13 discipline; composite-PK precedent exists for role_permissions, but refund idempotency is a new surface); timestamps server-default; monetary precision Numeric(12,2) (certified pattern); rollback: drop table/enum (reversible migration).
- Enums: no new enum ratified in this ADR (status token deferred to implementation review of the single-state option; invoicestatus unchanged — D5).

## 16. PostgreSQL / SQLite — migration rules preserved

- Single Alembic head (currently `a98ef970128f` — must remain a linear chain).
- PostgreSQL roundtrip on a throwaway PG (add → upgrade head → downgrade → verify identity), the established BCMP certification step.
- Legacy data intact: 0-row finance tables; dev DB untouched until the authorized implementation runbook step.
- Shared SQLite chain: new table added to the shared chain via the standard additive migration — **no unique constraint added without evidence** (see §15).
- Rollback verification mandatory (up/down roundtrip byte-identical).
- Server defaults for new NOT NULL fields (created_at/version; tenant_id provided by application, never client-supplied).
- Expected certification requirements (future): migration add/downgrade roundtrip; PG smoke; alembic heads == 1; current == head; dev DB still 93 rows policy-check.

## 17. Accounting / Ledger Boundary — explicitly ratified OUT

v1.1 does **NOT** introduce: general ledger, double-entry bookkeeping, cash ledger, bank reconciliation, payment gateway, accounting journal engine.

**Why:** a refund is an AR financial fact representing money returned — a money-out sibling of the certified money-in payment facts. It is not a reason to resurrect the rejected ledger island (ADR-035: GL/ledger_entries/cash sessions/bank reconciliation vocabulary rejected with 0 production artifacts; certified Finance is a single AR book — accounts receivable, not accounts recording). Any future accounting capability requires a **separate ADR** — this ADR explicitly does not authorize it.

## 18. Auditability

Required audit information (all present in the refund fact + event, no independent audit subsystem — reuse existing architecture):
- who initiated: the creating principal is captured as the event actor (transient); a persistent actor column is BOARD DECISION (RT-2 consequence — default DEFERRED, no certified table persists actors);
- when: created_at (server);
- amount, original financial fact (contract/invoice/payment refs), reason: on the row;
- resulting status: contract state (CANCELLED only after full coverage) and refund RECORDED are derivable from rows + events;
- external reference (if provided): data-only column (D4).

No new audit subsystem is created — events + additive rows are the audit trail, per certified discipline.

## 19. Tenant Isolation

- Refund creation and reads derive tenant identity exclusively from `ICurrentUser.tenant_id` (existing FastAPI dependency pattern).
- No client-supplied tenant ownership — the tenant argument is never accepted from the request body.
- Cross-tenant references fail per established ownership semantics: referenced contract/invoice/payment must exist AND belong to the caller's tenant, else 403 (ID-008A ownership-probe pattern) or 404 (non-disclosure).
- Refund aggregates are tenant-scoped in the repository (tenant_id filter on every load, mirroring certified finance repos).

## 20. Backward Compatibility

- Existing invoices, payments, contracts, Finance endpoints, permission codes, and RBAC snapshots: **unchanged, fully compatible** — additive surface only.
- Existing paid-contract cancellation behavior (409) does **not** silently change: the certified guard remains until implementation ships the conditional path, and even then 409 persists for every non-covered state (§10).
- OpenAPI grows by the §13 routes only; 85 paths / 114 ops → +4 paths / +6 ops (estimate, to be certified at implementation).
- Registers/ADR_INDEX frozen-format preservation; no historical rows replaced.

## 21. Test / Certification Contract (future implementation gate, BCMP Constitution 8-layer model)

At minimum:
1. **Domain invariants:** A-1…A-10 unit tests (amount>0; cap; tenant; references; immutability; stale; no-money-from-nothing)
2. **Partial/full refunds:** §9 matrix as parameterized tests
3. **Duplicate/idempotency:** key replay; cumulative-cap double-refund 409
4. **Authorization:** 401/403 matrix for the 2 new codes; seed-snapshot convergence (90 → 92 canonical)
5. **Tenant isolation:** cross-tenant create/read 403
6. **Stale version:** concurrent CreateRefund conflict 409
7. **Cancellation interaction:** 409 preserved without refunds; cancel proceeds with full coverage; post-cancel refund refused
8. **Immutable payments/invoices:** regression — no update/delete surfaced by refund paths
9. **Migration roundtrip:** add/downgrade identity on throwaway PG + SQLite chain, single head, current == head
10. **PostgreSQL smoke:** runtime health on throwaway PG
11. **API behavior:** §13 endpoint contract tests
12. **Certified Finance regression:** existing 92-test vertical green
13. **Full-suite regression:** 2,416 tests + N new (N ≈ 25–40), 0 failures

## 22. Decision Matrix (mirrors Phase-0; recommendation unchanged — Option A)

| Criterion | A — Minimal AR Refund Ext. | B — Dedicated Refund BC | C — Full Ledger / Double-Entry | D — Defer |
|---|---|---|---|---|
| DDD alignment | HIGH (AR subdomain) | LOW (under-justified BC) | LOW (rejected vocabulary) | n/a |
| Clean Architecture | HIGH (certified patterns reused) | MEDIUM (new kernel surface) | LOW (island machinery) | n/a |
| Migration risk | LOW (one additive table) | MEDIUM (new BC wiring) | HIGH (new tables/ledger) | n/a |
| Backward compatibility | HIGH (additive only) | MEDIUM | LOW | n/a |
| Financial integrity | HIGH (A-1…A-10) | MEDIUM | MEDIUM (unproven) | n/a (gap persists) |
| Tenant compatibility | HIGH (same pattern) | MEDIUM | LOW | n/a |
| Identity compatibility | HIGH (2 new codes) | MEDIUM | LOW | n/a |
| Operational simplicity | HIGH | MEDIUM | LOW | n/a |
| Auditability | HIGH (row + event) | MEDIUM | MEDIUM | n/a |
| Future scalability | MEDIUM (partial policy = extension) | MEDIUM | HIGH (if ever needed — separate ADR) | LOW (R-02 persists) |

Evidence confirms Phase-0: **Option A remains the recommendation** (no contradicted conclusions).

## 23. Non-Goals

Explicitly excluded: general ledger; double-entry accounting; bank reconciliation; payment gateway integration; unrelated Finance redesign; GroupPriceSet (ADR-030 R-7); Scheduling; Teacher BC modernization; Universal Person. None is authorized by this ADR; any requires its own Discovery + ADR.

## 24. Risks — R-01…R-10 carried forward (Discovery §14) + design risks

| ID | Finding | Impact | Mitigation | Owner | Status |
|---|---|---|---|---|---|
| R-01 | Cancelled contracts with stranded money | Financial misreporting | Guard amendment + refund fact (this ADR) | Finance BC | OPEN (accepted) |
| R-02 | Paid contract cannot cancel (guard) | Operational loss | Refund-then-cancel path (D6) | Finance BC | OPEN (addressed) |
| R-03 | Refund > paid (money from nothing) | Financial integrity | A-2/A-10 caps enforced | Finance BC | OPEN (mitigated) |
| R-04 | Cross-tenant refund refs | Isolation breach | §19 tenant rules + ownership probes | Identity/Finance | OPEN (mitigated) |
| R-05 | Duplicate refund submission | Double payout | idempotency key + cumulative cap | Finance BC | OPEN (mitigated) |
| R-06 | Concurrent refund/cancel races | Inconsistent states | Version guard → 409 | Finance BC | OPEN (mitigated) |
| R-07 | No idempotency precedent on certified tables | Design risk | New unique surface evaluated at implementation (§15) | Finance BC | OPEN (mitigated) |
| R-08 | Ledger rejection guard (R-08) | Reintroducing island | §17 explicit boundary; certification check | ARB | OPEN (monitored) |
| R-09 | Unratified business policy | Scope creep | RT-1…RT-6 confirmation gate before implementation | Board | OPEN (pending) |
| R-10 | Enum/status drift on invoices | Vocabulary contamination | D5 unchanged-invoice ratification + no new enum without evidence | ARB | OPEN (mitigated) |
| R-D1 | Two-step authorization pressure | Infrastructure invention | D2/RT-2 single-step scope; separate ratification | Board | OPEN (monitored) |
| R-D2 | Post-cancel refund demand | Ordering violation | D6 consequence documented; cancel-then-refund = separate ratification | Board | OPEN (monitored) |

Owners are existing roles only (Finance BC, Identity platform, ARB, Board) — no invented owners.

## 25. ADR-040 Acceptance Criteria (implementation gated)

Implementation is allowed **only if all**:
1. RT-1…RT-6 confirmed by the Board (or the ADR amended);
2. domain boundary remains AR (no new BC, no ownership drift);
3. no rejected ledger machinery reintroduced (§17 audit);
4. tenant isolation preserved (§19);
5. payment/invoice immutability preserved (A-5/A-6);
6. idempotency defined (A-7 + key surface);
7. migration additive (single head; §15/§16);
8. rollback defined (roundtrip verification);
9. certification checklist executed (§21);
10. no certified BC ownership drift (BCMP-008 surface untouched).

## 26. Final Status

**BASELINE** — Current HEAD: `de9cd3a`; Finance: BCMP-008 certified; Discovery: GO; Preferred option: A; Implementation: **NOT AUTHORIZED**; ARB decision: **APPROVED WITH RATIFICATION ITEMS** (2026-08-10) → **FULLY RATIFIED → FROZEN** (RT-1…RT-6 CONFIRMED 2026-08-10 — `verification/ADR_040_RATIFICATION_REVIEW.md`).

**ARB DECISION:** The six business decisions §6 are each ratified at a v1.1 default with evidence-based rationale (D1 cap is architectural; D2/D5/D6 follow certified patterns; D3 follows the Enrollment precedent; D4 recording-only is forced by the absence of any execution machinery). The architecture is fully resolved. However, each default's *business* face is not derivable from repository evidence (no refund policy artifact exists anywhere) — the business components are marked UNKNOWN / BOARD DECISION REQUIRED. Per the ratification rule, the ADR is therefore **APPROVED WITH RATIFICATION ITEMS** (RT-1…RT-6). No business policy is fabricated.

---

## Final Status

**ADR-040 — Finance v1.1 Refunds AR Extension — APPROVED WITH RATIFICATION ITEMS 2026-08-10.**

The AR-boundary decision (Option A), invariants A-1…A-10, boundary §4, ledger exclusion §17, tenant rules §19, and acceptance criteria §25 are ratified in full. Implementation remains **NOT AUTHORIZED** until the Board confirms RT-1…RT-6 (§6, §24 R-09). BCMP-013 numbering conflict with the Scheduling reservation is a governance note for the future implementation authorization — Scheduling remains NOT AUTHORIZED (ADR-030 roadmap, unranked); no BCMP number is assigned by this ADR. This document is governance-only: zero code, zero schema, zero migrations, zero commits.


**Ratification closing (2026-08-10, appended):** RT-1…RT-6 CONFIRMED by the ARB ratification review (`verification/ADR_040_RATIFICATION_REVIEW.md`) — this ADR is **APPROVED → FROZEN**. Implementation is **ELIGIBLE for a separate authorization decision and remains NOT AUTHORIZED**. Ratified decision text above is untouched; this closing is appended.
