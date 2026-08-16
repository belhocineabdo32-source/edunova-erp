# ADR-040 — RT-1…RT-6 RATIFICATION REVIEW

**Finance v1.1 Refunds — ARB ratification review of the six business-facing ratification items.**

| | |
|---|---|
| **Status** | ARB ratification review — 2026-08-10 |
| **Scope** | RT-1…RT-6 of ADR-040 (APPROVED WITH RATIFICATION ITEMS) — Option A — Minimal AR Refund Extension |
| **Mode** | **GOVERNANCE / DECISION ONLY** — no code, no tables, no migrations, no tests, no API/seed/CI changes, no Finance implementation changes, no implementation files, no commits |
| **Baseline** | HEAD `de9cd3a` (unchanged); Finance BCMP-008 certified; ADR-040 APPROVED WITH RATIFICATION ITEMS 2026-08-10 |
| **Authoritative inputs** | ADR-040 (draft defaults, invariants A-1…A-10, §22 matrix); `verification/FINANCE_V1_1_DISCOVERY_REPORT.md`; ADR-035; ADR-022/ADR-022-N4 (C8/C9); certified BCMP-008 implementation (entities/handlers/router/DTOs/tests); Identity capability (TECH-003 claims, seed conventions) |

**Harness rule respected:** the repository contains NO authoritative refund-policy artifact — no refund table, no refund code, no refund policy document. Nothing below converts an assumption into business policy: every ratified default is either (A) directly supported by repository evidence, (B) partially supported with an explicit boundary, or (C) unsupported and therefore NOT ratified. Assumptions are marked as such.

---

## 1. Evidence Review (independent, per item)

Evidence artifacts re-inspected for this review (paths relative to repo root):

- `docs/architecture/adr/ADR-040-finance-v1-1-refunds.md` — §6 (six decisions), §7 (field classification), §8 (invariants A-1…A-10), §9 (partial/full matrix), §10 (guard conditionalization), §15 (persistence), §19 (tenant), §21 (certification contract).
- `verification/FINANCE_V1_1_DISCOVERY_REPORT.md` — S2 (boundary inventory), S4 (money flow), S5 (R-02 scenarios), S6 (concept inventory), S7 (invariants I-1…I-8/P-1…P-6), S15/S16 (option choice, scope).
- `docs/architecture/adr/ADR-035-finance-domain-modernization.md` — Finance = AR single BC; enums verbatim from live PG (`contractstatus` ×4, `invoicestatus` ×4, `paymentmethod` ×6); cash-session/payment-request/ledger/refund/credit machinery **rejected** (0 production artifacts); refunds deferred to its own Discovery + ADR.
- `docs/architecture/adr/ADR-022*.md` records + `ADR_INDEX.md` C9 row — "Enrollment cancellation → refund — DEFERRED (v1.1)" (deferral lifted by ADR-040).
- `backend/app/schemas/finance.py` — `PaymentCreate`: `amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)`; `method: str` verbatim `paymentmethod` label (`^(CASH|CHEQUE|CARD|BANK_TRANSFER|ONLINE|WALLET)$`); `reference: str | None = Field(default=None, max_length=100)`; `model_config = ConfigDict(extra="forbid")`. → precision cap, positive-amount convention, optional-external-reference convention, strict-DTO convention.
- `backend/app/domains/enrollment/entities/enrollment.py` (lines 256/270/284) — `withdraw/fail/cancel(self, reason: str = "")` → **free-text reason precedent**.
- `backend/app/api/v1/finance.py` — per-endpoint `require_permission("finance.<entity>_<action>")` gating (contract_view/create/cancel, invoice_view/create, payment_view/record); claim-backed authorization (TECH-003); tenant from `ICurrentUser.tenant_id`; NO delete permissions anywhere (CANCELLED/PAID terminal).
- `backend/scripts/seed_identity_roles.py` — canonical matrix (super_admin 27 / School Admin 55 / Teacher 8 = 90), family-per-BC conventions, convergent pruning; no approval-role or request/approval machinery exists in the seed or Identity domain.
- `backend/tests/application/finance/test_finance_application.py` — certified guard test `test_cancel_blocked_when_paid_409`.
- Certified Finance entities — `FinancialContract` (ACTIVE→CANCELLED terminal; amount = base−discount+fee ≥ 0), `Invoice` (PENDING→PARTIALLY_PAID→PAID terminal; balance), `Payment` (write-once immutable; amount ≤ balance; overpayment 400).

Classification per item:

| Item | Evidence classification |
|---|---|
| RT-1 | **A** (architectural cap, precision, zero/multi-payment semantics) + **B** (full-amount default — C9 deferral implies money return on cancellation; no contrary artifact; no commercial policy artifact exists) |
| RT-2 | **A** (single-step pattern — zero approval machinery platform-wide; permission naming convention `finance.<entity>_<action>` is exact for `refund_view`/`refund_create`; claim-based auth pre-existing) |
| RT-3 | **A** (free-text format — Enrollment precedent) + **B** (required-ness — no precedent requires a reason; ratified here as an audit-integrity choice under A-9, not as a business requirement) |
| RT-4 | **A** (recording-only — the certified payment fact `reference` field precedent; zero payment-execution machinery exists anywhere) |
| RT-5 | **A** (invoice status machine verbatim from PG; no refunded state exists in PG/code; immutability enforced) |
| RT-6 | **A** (two standalone certified commands; guard architecture conditionalization; idempotency + state-terminal retry semantics) |

No item classifies **C**. No general finance assumption was used as evidence.

## 2. RT-1 — Refund Amount

**«Full refund ≤ refundable amount. Partial/deduction policies deferred.»**

**Definition of `refundable` under the certified payment model** (derived, not invented):

> `refundable(invoice) = Σ payments(invoice) − Σ prior refunds(invoice)` — with `Σ refunds(invoice) ≤ Σ payments(invoice)` (invariant A-2, cumulative).

Verified semantics under the certified model:

- **Multiple payments:** the cap aggregates across all payments of the invoice (payments are insert-only; each ≤ balance at its time; sum is deterministically derivable).
- **Partial payments:** cap = the recorded total actually received (nothing more is ever received — overpayment is rejected 400 by `RecordPayment`).
- **Zero payments:** refundable = 0 → **no refund row is creatable** (A-1 amount > 0 conflicts); the contract cancels uncovered via the existing, unchanged path. Consistent with ADR-040 §9.
- **Already-refunded amount:** subtracted in the cumulative cap — repeated refunds are allowed only while a positive remainder exists; the final refund may equal the remainder exactly.
- **Amount precision:** Numeric(12,2) — identical discipline to `PaymentCreate.amount` (max_digits=12, decimal_places=2, gt=0). No finer/coarser unit is introduced.
- **Cumulative refunds:** per-invoice cumulative cap (A-2); contract-level coverage for cancellation (RT-6) is `Σ refunds(contract) ≥ Σ payments(contract)` — a conjunction of per-invoice caps, never an independent upper bound.

**PROPOSED DEFAULT (ADR-040 §6 D1, ratified here):**
full refund ≤ refundable per invoice; partial/deduction policies deferred — the ONLY enacted business rule is "return all money received against the voided contract's invoices".

**ARCHITECTURAL INVARIANT (ratified):**
`refund.amount ∈ (0, refundable_remaining]` enforced numerically at command execution; idempotency key prevents double-submission (A-7); stale updates fail (A-8, version guard).

**BUSINESS POLICY (the deferred boundary):**
any amount rule other than "full refundable" — services-consumed proration, cancellation fees, percentage/deduction engines, minimum amounts — is **NOT ratified** and requires a separate Board ratification before any such engine may be implemented. This boundary is explicit, not implied.

**RATIFICATION: CONFIRMED** — the architectural cap and precision are directly supported (A); the full-amount default is the minimal evidence-supported reading of C9 with no contrary artifact (B) and is enacted **only** as the scope of v1.1.
## 3. RT-2 — Authorization

**«Single-step authorized operation. No approval workflow. Proposed permissions: finance.refund_view, finance.refund_create.»**

Evidence findings:

- **Single-step:** zero approval/request/execution machinery exists anywhere in the certified platform — no two-step command in any BC; Identity/RBAC contains no approval concepts; the rejected Workflow island confirms no ratified approval engine. Every certified money command (`RecordPayment`, `CancelContract`) is a single authorized act. Creating `CreateRefund` as a single authorized command is pattern-identical (A).
- **Permission naming:** the certified convention is `finance.<entity>_<action>` per endpoint gating (`contract_view/create/cancel`, `invoice_view/create`, `payment_view/record`). `finance.refund_view` and `finance.refund_create` conform exactly (A). Viewing a refund requires `refund_view`; creating requires `refund_create` — both design-ratified HERE and added to the canonical seed **only at implementation** (90 → 92; super_admin + School Admin; Teacher unchanged — ADR-040 §14).
- **No approver role:** confirmed — no role exists or is created; no ratification of new roles (Identity/RBAC architecture reused verbatim).
- **Claims/tenant:** authorization evaluates purely from `ICurrentUser` claims (TECH-003 `ClaimAuthorizationService`); tenant per ADR-040 §19 — never client-supplied.

**Decision: CONFIRMED** — with the explicit note that the two permission codes are ratified as DESIGN ONLY; no permission row is added to any seed or database by this review.

## 4. RT-3 — Reason

**«Required free-text reason. Controlled taxonomy deferred.»**

Evidence findings:

- **Free text:** the only certified reason precedent is `Enrollment.withdraw/fail/cancel(reason: str = "")` — a free-text string (A). No controlled code list exists anywhere; no vocabulary artifact for reasons; ADR-035 vocabulary-freeze discipline prohibits inventing an enum without live-PG evidence. Free text is confirmed.
- **Required-ness:** the enrollment precedent makes reason OPTIONAL (default `""`). The ADR-040 default upgrades it to REQUIRED — this is ratified here as a **data-integrity choice**, not a business requirement: a refund is an auditable money-out fact and invariant A-9 (auditability) needs the reason on the record for every refund; certified DTOs already enforce required fields on money facts (`PaymentCreate` requires `amount` and `method`, extra fields forbidden). No artifact forbids a required reason. The residual empty-string semantics (accept `""` vs reject empty after strip) is an implementation detail consistent with either reading and is resolved at implementation under the A-9 rationale.
- **Optional note / controlled taxonomy:** not required by any evidence; both remain DEFERRED extensions.

**Decision: CONFIRMED** — free-text format (A); required-ness ratified as an audit-integrity choice under A-9 (B→confirmed with explicit rationale); controlled taxonomy NOT created, remains deferred.

## 5. RT-4 — Method of Return

**«Refund RECORDING ONLY. EduNova does not execute the actual money transfer.»**

Evidence findings:

- **REFUND RECORD vs ACTUAL MONEY MOVEMENT:** the certified platform records payment FACTS and executes nothing — no gateway, no processor integration, no money-transmission code exists anywhere. `PaymentCreate.reference` (optional external reference, max_length=100) is the exact precedent for recording an external handle without touching it. EduNova is an accounting records system, not a payment processor (A).
- **v1.1 recording semantics (ratified):** the refund row IS the money-return financial fact; the original payment method is derivable from the referenced payments; a selected return method and an external reference are recorded purely as DATA if available (optional fields mirroring `reference`); no transmission is attempted, no provider integration is designed, no webhook/verification machinery is introduced.
- **Business consequence:** actual disbursement happens outside the system (ops/manual). A future processor integration is a separate capability requiring its own ADR — explicitly not authorized by ADR-040 and not authorized here.

**Decision: CONFIRMED** — recording-only is directly supported (A); no external reference is ever REQUIRED (optional, mirroring `PaymentCreate.reference`); no payment-provider integration is introduced.

## 6. RT-5 — Invoice Status

**«Invoice status remains unchanged. Refund is a separate financial fact.»**

Evidence findings:

- **Current semantics (traced):** `Invoicestatus` is ratified verbatim from live PG — PENDING/PARTIALLY_PAID/PAID/CANCELLED; no `refunded`/`partially_refunded` state exists in the PG enum, the ORM, or any code; the invoice balance decreases only via payments and settles exactly at 0 (InvoiceSettled); invoice rows are never mutated after issuance (I-6) and no reopen/reverse command exists.
- **Separate-fact safety:** refunds reference invoices (reference-only FKs); the refund record plus the existing payment records fully determine the net money position: `net_received(invoice) = Σ payments − Σ refunds`. Auditability is preserved (rows + RefundRecorded event + created_at + reason — A-9) without touching invoice state. Reporting combines the two books; the certified invoice machine is untouched.
- **Genuine business requirement for a status change:** none is evidenced — no policy artifact, no consumer, no downstream system that reads a refunded state exists in the repository. Per the rule "do not invent a status machine without evidence", no state is added.

**Decision: CONFIRMED** — invoice status stays UNCHANGED; the refund is an independent auditable fact; no new status, no status machine, no mutation of historical invoice state.

## 7. RT-6 — Refund / Cancellation Order

**«Refund first, then cancellation. Two separate ratified commands. Existing 409 cancellation guard remains for uncovered states.»**

Evidence findings:

- **Refund succeeds, cancellation fails:** refund rows persist as valid additive facts (they are not dependent on the cancel outcome); the cancellation command is simply retried — the guard re-evaluates on each attempt and the coverage condition is monotonic (refunds only accumulate). No compensation, no rollback, no distributed transaction required. Refund idempotency (A-7) prevents double-refund on retry.
- **Cancellation succeeds without a refund:** IMPOSSIBLE under the ratified rules — the guard admits CANCELLED only when the contract has 0 payments OR refunds cover all payments (`Σ refunds(contract) ≥ Σ payments(contract)`). An uncovered paid contract always yields 409, exactly as certified today.
- **Atomicity:** NOT required — the ordering is enforced by the guard invariant (application logic over two immutable-append fact sets), not by a compound transaction. Both commands remain single-BC, single-DB, per-command transactions (no 2PC, no outbox, no sagas — none of which the platform has or needs for this).
- **Retry/idempotency sufficiency:** confirmed — refund: idempotency key + cumulative cap (A-7/A-2); cancel: deterministic terminal state (ACTIVE→CANCELLED once; a retried cancel after success surfaces the terminal state per certified semantics) — the existing command semantics are preserved, only the guard's admission condition changes.
- **The 409 guard:** conditionalized, never removed — 409 remains for every paid contract without full refund coverage; uncovered behavior is byte-identical to the certified guard (test `test_cancel_blocked_when_paid_409` remains green for the uncovered path).

**Decision: CONFIRMED** — refund→cancel as two commands with guard-enforced ordering; no distributed transactions; the 409 guard is conditionalized, not removed.

## 8. Cross-Decision Consistency

Checked as a set:

| Axis | RT-1…RT-6 joint behavior | Consistent? |
|---|---|---|
| Refundable amount | per-invoice cap; cumulative; contract coverage derived | ✓ (no independent contract cap — no conflict) |
| Invoice immutability | RT-5 untouched state; RT-1 cap references payments only | ✓ |
| Payment immutability | refunds never rewrite/delete payments (A-5) | ✓ |
| Cancellation | RT-6 guard conditional on RT-1 coverage; RT-5 irrelevant to cancel | ✓ |
| Idempotency | A-7 key + RT-6 retry; cumulative cap prevents double money | ✓ |
| Tenant isolation | §19 exclusive from ICurrentUser; all refs same-tenant | ✓ |
| Authorization | RT-2 single-step codes; no approver; claims-based | ✓ (RT-6 cancel still requires `finance.contract_cancel`) |
| Auditability | A-9: actor (event), when (created_at), amount, refs, reason (RT-3), external ref (RT-4) | ✓ |

**No contradiction found. Ratification proceeds.** (The actor-column DEFERRED item is not a contradiction — A-9 is satisfied by rows + events without a persistent actor column; the DEFERRED form is an optional enhancement, not a gap.)

## 9. Board Ratification Table

| Item | Proposed Default | Evidence | Business Policy Required | Decision |
|---|---|---|---|---|
| RT-1 | Full refund ≤ refundable (per invoice); partial/deduction deferred | A: cap/precision/zero/multi-payment semantics; B: full-amount = minimal C9 reading | Only "full refundable" enacted; any other amount rule requires separate ratification | **CONFIRMED** |
| RT-2 | Single-step; no approver; `finance.refund_view` + `finance.refund_create` | A: zero approval machinery; exact naming convention; claims auth | None (design-ratified; codes added at implementation only) | **CONFIRMED** |
| RT-3 | Required free-text reason; taxonomy deferred | A: Enrollment free-text precedent; 
B: required-ness ratified under A-9 | None (audit-integrity, not commercial) | **CONFIRMED** |
| RT-4 | Recording only; external ref optional data | A: payment-fact reference precedent; zero execution machinery | None (disbursement is ops, outside system) | **CONFIRMED** |
| RT-5 | Invoice status unchanged; separate fact | A: verbatim invoicestatus; no refunded state anywhere | None (no evidenced requirement) | **CONFIRMED** |
| RT-6 | Refund→cancel, two commands; 409 conditionalized | A: command architecture; guard conditionalization; retry/idempotency | None | **CONFIRMED** |

## 10. ADR Status

**All six ratification items are CONFIRMED.** Per the ratification rule:

- **ADR-040 becomes APPROVED → FROZEN** (2026-08-10). The architecture (Option A — Minimal AR Refund Extension) and the six business defaults are fully ratified.
- **Implementation becomes ELIGIBLE for a separate authorization step** — it remains NOT STARTED and NOT authorized by this review; the separate authorization decision (incl. BCMP-cycle numbering — the BCMP-013 name conflicts with the Scheduling reservation) is the Board's next governance act.
- The only enacted business rule is the RT-1 full-refundable default; every deferred face (partial/deduction policies, controlled taxonomy, approver workflow, transfer execution, invoice-status change, cancel-then-refund/atomic ordering) remains explicitly outside v1.1 and requires a separate ratification.

---

# FINAL OUTPUT

ADR-040 RATIFICATION REVIEW

RT-1: CONFIRMED
RT-2: CONFIRMED
RT-3: CONFIRMED
RT-4: CONFIRMED
RT-5: CONFIRMED
RT-6: CONFIRMED

Architecture: Option A — Minimal AR Refund Extension (frozen)

Implementation: NOT STARTED — eligible for separate authorization, NOT authorized

Final ADR status: APPROVED

Next: IMPLEMENTATION AUTHORIZATION (Board decision — incl. BCMP-cycle numbering: BCMP-013 name conflicts with Scheduling reservation; Scheduling remains NOT AUTHORIZED)

Final Verdict:

✓ ADR-040 FULLY RATIFIED — FROZEN
