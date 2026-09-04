# EDUNOVA V3 — FINANCE DEEP PRODUCT AUDIT

**Mode:** READ-ONLY / NO IMPLEMENTATION — no code, database, migration, seed, test, or permission was modified by this act.
**Date:** 2026-08-22
**Branch:** `feat/frontend-ux-01` @ `b506d9d` (working tree WIP)
**Live DB probe:** `edunova-postgres` / `edunova` — read-only `SELECT` only.

**Method.** The Finance product model is reconstructed from the documentation graph *first*, then compared against the implementation. Current API exposure is never treated as proof that a business model is complete. Contradictory documents are reported as conflicts with their chronology, never silently reconciled. Where a rule is not found, it is marked OPEN and the source gap is cited — no rule, percentage, or field is invented.

---

# A. FINANCE SOURCE-OF-TRUTH HIERARCHY

Finance documentation exists in **two repositories with different authority**. Conflating them is the single largest interpretation risk in this audit.

| Tier | Artifacts | Authority | Notes |
|---|---|---|---|
| **T1 — Certified / binding** | `docs/architecture/adr/ADR-035-finance-domain-modernization.md` (**FROZEN** 2026-08-05), `ADR-040-finance-v1-1-refunds.md`, ADR-027/028 (tenancy, additive-only schema), live PostgreSQL schema, identity permission seed | **Binding.** Overrides everything below on any point of conflict. | ADR-035 defines Finance as **Accounts Receivable only** |
| **T2 — Ratified governance (decided ≠ implemented)** | ADR-044 Phase-0 decision register (Q7, Q16), `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md`, `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md`, ADR-045 (documents/receipts) | **Binding as decisions**, explicitly **not** authorizations to build | ADR-044 register states verbatim: "DECIDED ≠ IMPLEMENTED: zero application changes" |
| **T3 — Original product vision (historical)** | `edunova-blueprint/docs/finance/*` (FIN-000 Business Discovery: 12 processes, 38 `BR-FIN-*` rules, 7 policies, 5 lifecycles), `governance/FINANCE_BOUNDARY_REVIEW.md`, `governance/FINANCE_PIPELINE.md`, `governance/BUSINESS_DECISIONS.md` (BD-005/009/011/025/026/027), `knowledge/UBIQUITOUS_LANGUAGE.md`, `docs/admission/ADMISSION_DOMAIN_SPEC.md` | **Not binding.** Recovered intent, partly superseded | This is the layer the mission asked to recover |
| **T4 — Rejected implementation island** | `tasks/FIN-003…FIN-007`, `verification/FIN-007_AUDIT_REPORT.md` — BillingAccount, CashSession, PaymentRequest, LedgerEntry, FinancialDiscount, CreditTransfer, Receipt, PaymentAllocation | **REJECTED** by ADR-035 §R-2/R-4 | Rejected for having **0 production artifacts**, not for being bad business ideas |

**The load-bearing distinction (cited, not inferred).** ADR-035 rejected the *island implementation* because the code was authored against a parallel data model that never existed in PostgreSQL ("7 island tables, 0 in PG"). The Finance v1.1 Discovery makes the scope of that rejection explicit: *"'Refund workflow' rejected **now**, deferred **v1.1** — rejection is about absent production evidence, not an eternal ban"* (`verification/FINANCE_V1_1_DISCOVERY_REPORT.md:16`). ADR-040 then proved the mechanism by reviving refunds through a full Discovery + ADR cycle.

**Consequence for this audit:** the T3 vision is *recoverable business intent that no longer has architectural standing*. Any T3 concept can only re-enter the product through fresh production evidence + Discovery + its own ADR (`ADR-035 §13`; Finance v1.1 Discovery R-10). Reporting a T3 concept below is therefore never a recommendation to build it.

---

# B. GUARDIAN / FAMILY MODEL

**Headline finding: no Family, Household, or Family Account concept exists anywhere in the documentation graph — not as implemented code, not as deferred design, not as a rejected island concept. The mandatory search terms `family`, `household`, `family account`, and `responsible payer` return zero business-model definitions across both repositories.** The only recurring "family" token is the unrelated phrase "permission family". What exists instead is a **Guardian**, and its history is a chain of progressive demotion.

### B.1 The documented relationship, in chronological order

| Stage | Model | Source | Status |
|---|---|---|---|
| Vision (T3) | **Guardian = Entity** with its own identity, child of the `AdmissionRequest` aggregate. Explicitly: *"Guardian is an Entity; can be shared across multiple AdmissionRequests"* and *"Has identity; may have multiple children over time"* | `ADMISSION_DOMAIN_SPEC.md:540`, `ADMISSION_BOUNDARY_REVIEW.md:43` | **SUPERSEDED** |
| Vision (T3) | Guardian fields: `id`, `name`, `relationship` (Parent / Grandparent / **Sibling**), `phone`, `email`. Optional — *"adult learner has no guardian"* | `ADMISSION_DOMAIN_SPEC.md:116-124, 541` | **SUPERSEDED** |
| Identity phase | *"Universal Person — cross-tenant identity anchored by `person_id`"* + *"Guardian model"* recorded as a Phase-3 platform capability | `docs/architecture/ARCHITECTURE_HISTORY.md:159-163` | **SUPERSEDED — the same entry records the rejection** |
| Certified (T1) | **Person and Guardian entities REJECTED.** R-4: *"Island models applicant/guardian as entities duplicating real `students.guardian_name/guardian_phone` columns… **REJECT Person/Guardian entities.** Applicant + guardian data become **embedded value objects**"* | `ADR-033 §R-4`, rows 32/46/58/59/229 | **BINDING** |
| Certified (T1) | Student BC ratifies *"stored legacy-parity attributes — **no guardian machinery**"*; `guardian entity beyond the marked two columns` is frozen out of the vocabulary | `ADR-037 §R-9`, lines 75/234 | **BINDING** |

**Current authoritative model:**

```
students (row)
  ├── guardian_name   VARCHAR   -- free text, nullable
  └── guardian_phone  VARCHAR   -- free text, nullable
```

Verified live: `students` columns include `guardian_name, guardian_phone` and nothing else guardian-related. There is no `guardians` table, no `person` table, no join table, no `payer_id`. Admission carries the same two fields as an embedded `GuardianData` value object (`ADR-033 §5.2`, row 81) and is forbidden from maintaining a second person record.

### B.2 Direct answers to the mandated questions

| Question | Documented intent (T3) | Current authoritative answer (T1) | Status |
|---|---|---|---|
| Can one guardian have multiple students? | **YES** — "may have multiple children over time" | **NOT REPRESENTABLE.** Guardian is a string copied onto each student row; two siblings have two unrelated strings with no identity, no dedup, no link | **WRONG MODEL** vs intent |
| Can one student have multiple guardians? | Not stated anywhere | **NO** — exactly one name + one phone per student | **NOT DOCUMENTED** (both tiers) |
| Is guardian a Person profile? | Yes (Person + Guardian entities, `person_id` anchor) | **NO** — entities explicitly rejected; `PersonId` exists in the Identity kernel but *"IAM holds only `person_id`… No IAM Person aggregate"* (`ID-001_IAM_BLUEPRINT.md:98`) and no BC owns a Person row | **REJECTED** |
| Is guardian responsible for payment? | **YES** — "Billing Contact: the guardian/parent responsible for payment… Receive invoices, make payments, receive receipts" (`FINANCE_BUSINESS_DISCOVERY §3`); consumers of Finance are "Guardians (pay)" | **NO LINKAGE EXISTS.** No finance table references a guardian, student, or person. `BillingContact` was island vocabulary, rejected with 0 artifacts (`ADR-035 §4`) | **MISSING** |
| Is financial responsibility different from legal guardianship? | **Never distinguished** in any document | Not represented | **OPEN — source gap.** No document anywhere separates payer from guardian |
| Is there a payer / responsible-party concept? | `BillingContact` (entity, island) + *"Finance may maintain separate billing contact"* (`FINANCE_BOUNDARY_REVIEW:110`) | **NONE.** `billing contacts` is in ADR-035's rejected-vocabulary list | **REJECTED / GOVERNANCE_REQUIRED** |
| What belongs to Guardian? | name, relationship, phone, email (T3 entity) | name + phone only | **PARTIAL** |
| What belongs to Student? | Identity, academic, contact | `students` row incl. Arabic names, code, status; `students.id` is *"identity-only"* (`ADR-037 §R-4`) | **IMPLEMENTED** |

**SOURCE:** ADR-033 §R-4, ADR-037 §R-9, ADMISSION_DOMAIN_SPEC §Guardian, FINANCE_BOUNDARY_REVIEW:110, ARCHITECTURE_HISTORY:159-163
**STATUS:** Guardian-as-entity **REJECTED**; Guardian-as-two-columns **IMPLEMENTED**; Family/Household **NEVER EXISTED**
**CURRENT IMPLEMENTATION:** two free-text columns on `students`, surfaced in `StudentForm.tsx` and the student list/detail
**TARGET UX:** no family UX is constructible on this model — see §N.3
**DEPENDENCY:** every family capability is blocked behind a **new guardian identity decision** (GOVERNANCE_REQUIRED, would need Discovery + ADR)

---

# C. THREE-SIBLING SCENARIO

**Finding: the documented three-sibling business scenario does not exist.** The exhaustive search for `sibling`, `siblings`, `three children`, `multiple children`, `family discount`, and `sibling discount` across both repositories returns exactly four substantive hits, and none of them is a scenario, a rule, or a calculation.

| # | Hit | What it actually says | Value as source truth |
|---|---|---|---|
| 1 | `FINANCE_BUSINESS_DISCOVERY.md:95` | The literal string **"- Sibling discount"** — one unelaborated bullet in a five-item list of discount *types* under process P-05 | Proves the **concept was contemplated**. No rule, no percentage, no owner, no trigger, no configuration |
| 2 | `ADMISSION_DOMAIN_SPEC.md:122` | `relationship` field example values: *"e.g., Parent, Grandparent, **Sibling**"* | Irrelevant — a sibling here is a *guardian relationship type*, not a family-billing concept |
| 3 | `ADMISSION_DOMAIN_SPEC.md:540` | *"Guardian has multiple children → Guardian is an Entity; can be shared across multiple AdmissionRequests"* | The **closest thing to a multi-child model** — and it is admission-side, not finance-side, and it was rejected (§B) |
| 4 | `governance/EDUNOVA_GENERIC_DOCUMENT_REPORT_ENGINE_GOVERNANCE.md:15` | MAS field evidence: *"The evidence shows **three consecutive receipts (NOT one receipt for three siblings)**"* | **The only empirical multi-sibling evidence in the repository — and it documents per-student receipts, contradicting a family-invoice model** |

### C.1 The mandated business-logic questions

Every one is unanswerable from source truth:

| Question | Answer |
|---|---|
| How is tuition calculated for 3 siblings? | **NOT DOCUMENTED.** No tuition calculation exists at all — see §E |
| How are discounts calculated? | **OPEN.** Sibling discount is a named type with **zero rule content**. Its percentage, base, cap, stacking order, and approval path are all absent |
| How are contracts created? | Per **enrollment**, one at a time. Three siblings = three students = ≥3 enrollments = ≥3 contracts. No grouping mechanism exists |
| How are invoices created? | One invoice per contract at contract creation. **No invoice can span two children** — `invoices.contract_id` is a single FK to one enrollment-anchored contract |
| How are payments allocated? | **One payment settles exactly one invoice.** `payments.invoice_id` is a single non-null FK; there is no allocation table. A parent paying for three children performs three payments |
| How are remaining balances calculated? | `invoices.balance = amount − Σ payments`, per invoice. A "family remaining" figure has no owner and no source |

**Explicitly not invented:** no family-discount percentage is proposed here. `FINANCE_BUSINESS_DISCOVERY` P-05 lists the type; `DiscountPolicy` (P-FIN-02) defines only *generic* ceilings (`max_percentage_discount` 50.0, `max_fixed_discount` 5000 DZD) that are not sibling-specific and were never implemented.

**SOURCE:** FINANCE_BUSINESS_DISCOVERY:95 (bullet only), ADR-045 governance:15 (contradicting field evidence)
**STATUS:** **OPEN — source gap.** The three-sibling scenario was never specified
**CURRENT IMPLEMENTATION:** none, and none is representable
**TARGET UX:** see §N.3 — the family roll-up in the mission brief is **not supported by source truth**
**DEPENDENCY:** guardian identity (§B) **and** a sibling-discount policy ratification — two separate governance decisions, in that order

---

# D. FINANCIAL OWNERSHIP MODEL

The certified answer is unusually clean and unusually narrow: **the obligation belongs to the enrollment, and nothing else in the system owes money.**

```
enrollment (Enrollment BC — owner)
     │  reference-only FK, NOT NULL, same-tenant
     ▼
financial_contracts  ── 1:N ──▶  invoices  ── 1:N ──▶  payments
   (Finance BC single-writer)                              │
                                                    refunds ┘ (reference-only)
```

`ADR-035 §4/§6`: *"Finance owns the 3 tables; **Enrollment owns `enrollments`** (reference-only anchor at `financial_contracts.enrollment_id`). No ownership duplication."* Finance never writes enrollments; Enrollment never writes contracts, invoices, or payments.

| Mandated question | Certified answer | Evidence |
|---|---|---|
| **Who owes money?** | The **enrollment**. Not the student, not the guardian | `financial_contracts.enrollment_id` NOT NULL FK — the only anchor Finance has |
| **Who is billed?** | Nobody, as a party. The **contract** is billed; the invoice carries no recipient at all | `invoices` columns: id, school_id, contract_id, number, due_date, amount, balance, status, created_at, version, tenant_id — **no payer, no student, no guardian** |
| **Who pays?** | Unrecorded. `payments` stores amount, method, optional free-text `reference`, `paid_at` — **the payer's identity is never captured** | live schema |
| **Who owns the balance?** | The **invoice** (`invoices.balance`). There is no account balance, no student balance, no family balance | `ADR-035 §5` |
| **Who receives the receipt?** | Whatever the ADR-045 template renders from the payment's data sources. There is no payer record to name | ADR-045 T5 receipt family |
| **Can one payment cover multiple children?** | **NO.** Single `invoice_id` FK, no allocation entity | live schema; `ADR-035 §4` rejects `payment_allocations` |
| **Can one invoice contain multiple enrollments?** | **NO.** Invoice → one contract → one enrollment. Also no line items exist | live schema |
| **Can one guardian have multiple contracts?** | **NO** — a guardian is not an entity and cannot be referenced | §B |
| **Can one student have multiple contracts?** | **YES**, indirectly — one per enrollment. Live data: 20 students, 22 enrollments | Deliberately surfaced un-merged as per-contract cards in `StudentAccounts` |

**The structural gap in one sentence:** Finance is anchored to *enrollments*, the UX is organised around *students*, and the business reality is that *guardians* pay — the second hop is a client-side join in the frontend, and the third hop does not exist anywhere in the system.

**SOURCE:** ADR-035 §4/§5/§6; live PostgreSQL schema
**STATUS:** **IMPLEMENTED** and certified for the enrollment-anchored model; **MISSING** for any payer model
**CURRENT IMPLEMENTATION:** `StudentAccounts` performs the enrollment→student roll-up in the browser
**TARGET UX:** keep student-first; do not imply a payer exists
**DEPENDENCY:** none for the current model; payer identity is GOVERNANCE_REQUIRED

---

# E. PRICING MODEL

### E.1 The documented chain vs. the implemented chain

```
DOCUMENTED (T3, BD-005 / BR-FIN-035):
Group ──owns price──▶ [read at invoice time] ──▶ PriceSnapshot ──▶ Invoice line items ──▶ Payment
                                                  (BD-026, deferred)  (TUITION/BOOKS/MATERIALS/ACTIVITIES)

IMPLEMENTED:
Human types three numbers into a form ──▶ contract.base_amount / discount_amount / registration_fee
                                      ──▶ invoice.amount = base − discount + fee   (single scalar)
```

**Not one link of the documented chain exists.**

| Element | Documented ownership | Source | Implementation reality |
|---|---|---|---|
| Group owns operational pricing | *"Finance never sets Group prices. Finance reads Group price at invoice time"* | **BR-FIN-035** (`FINANCE_BUSINESS_DISCOVERY:256`), restated at `FINANCE_BOUNDARY_REVIEW:112-113,141-145`, BD-005 | **`groups` has no price column.** No `GroupPriceSet` producer (ADR-030 R-7). Master matrix: *"NOT IMPLEMENTED"* |
| Monthly tuition price | Read as parameter at invoice creation (BR-023) | `FINANCE_BOUNDARY_REVIEW:97` | **MISSING** — `contract.base_amount` is manual entry |
| Book price | Group's Book Package at purchase time | **BR-FIN-004** | **MISSING** — no book sale, no book price consumption (Master scenarios E2: `BACKEND_MISSING` + `GOVERNANCE_REQUIRED`) |
| **PriceSnapshot** | Finance snapshots Group price at invoice creation; price changes never retroactive | **BR-FIN-002**, BD-009, BD-026, ADR-020 C8/D6 | **DEFERRED — approved, never built.** Master matrix: *"finance PriceSnapshot is the only deferred dating concern"* |
| Registration fee | Not in the T3 model at all | — | **IMPLEMENTED** (`registration_fee`) — an implementation-side addition with no vision-side source |
| Fee itemization | Invoice line items typed **TUITION / BOOKS / MATERIALS / ACTIVITIES** | **BR-FIN-007** | **MISSING.** `invoices` has one `amount` scalar; no line-item table exists |
| Pro-ration | Mid-month activation → pro-rated invoice | **BR-FIN-006** | **MISSING** — no pro-ration logic |

### E.2 Where each fee belongs

| Fee | Documented owner | Implemented location | Classification |
|---|---|---|---|
| Tuition | Group (price) → Finance (invoice line, TUITION) | `contract.base_amount`, manual | **WRONG MODEL** (manual entry ≠ price consumption) |
| Registration fee | undocumented | `contract.registration_fee` | **IMPLEMENTED, unsourced** |
| Discount | Finance (DiscountPolicy) | `contract.discount_amount`, manual, untyped | **PARTIAL** — see §F |
| Books | Group Book Package (BR-FIN-004); ADR-044 Q7 allows Product/Package pricing | nowhere | **MISSING / GOVERNANCE_REQUIRED** |
| Materials | Invoice line type MATERIALS (BR-FIN-007) | nowhere | **MISSING** |
| Activities | Invoice line type ACTIVITIES (BR-FIN-007) | nowhere | **MISSING** |
| Other fees | undefined | nowhere | **NOT DOCUMENTED** |

### E.3 Price level — the answer is "contract-level, by accident"

Prices are **not** group-level (no column), **not** policy-driven (no policy engine), **not** snapshot-based (deferred). They are **contract-level literals typed by a human at contract creation**, which is the one option the design documents never proposed. This is not a small divergence: it means the school's price list lives in the operator's head, and two contracts for the same level can silently differ with no audit trail and no rule violated.

**SOURCE:** BR-FIN-002/004/007/035, BD-005/009/026, ADR-020 C8/D6, ADR-030 R-7, ADR-044 Q7
**STATUS:** **DESIGNED + RATIFIED (ownership) / NOT IMPLEMENTED (everything)**
**CURRENT IMPLEMENTATION:** three manual numbers on `ContractForm`
**TARGET UX:** a price source must exist before any pricing UX is meaningful; do **not** build a price field into Finance — BR-FIN-035 forbids Finance owning it
**DEPENDENCY:** Group price field (BACKEND_MISSING, ADR-030 R-7 reopening) **or** ADR-044 Q7 Book pricing — see conflict **GC-3**

---

# F. DISCOUNT MODEL

### F.1 Every documented discount concept

| Concept | Source | Rule content found | Owner | Configuration | Timing | Historical preservation | Status |
|---|---|---|---|---|---|---|---|
| **Sibling discount** | `FINANCE_BUSINESS_DISCOVERY:95` | **NONE — name only** | unassigned | none | unspecified | unspecified | **OPEN** |
| **Family discount** | *(term absent from both repos)* | — | — | — | — | — | **DOES NOT EXIST** |
| **Early payment** | P-05 list | name only | Finance | none | unspecified | unspecified | **OPEN** |
| **Referral** | P-05 list | name only | Finance | none | unspecified | unspecified | **OPEN** |
| **Promotional** | P-05 list | name only | Finance | none | unspecified | unspecified | **OPEN** |
| **Scholarship** | BR-FIN-021 + Ubiquitous Language | *"applied as a discount on invoices"* — mechanism only, no eligibility rule | Finance | none | invoice time | unspecified | **OPEN** |
| **Manual discount** | BR-FIN-019/020 | percentage **or** fixed; approval required above threshold | Finance | `DiscountPolicy` (4 params) | invoice/billing setup | BR-FIN-032: *"must record the authorizing actor and reason"* | **PARTIAL — see F.2** |
| **Group-level discount** | BR-FIN-036 | *"Finance never defines discount policies for groups. Group may define its own (future)"* | Group (future) | none | — | — | **DEFERRED** |

`DiscountPolicy` (P-FIN-02) parameters, none implemented: `max_percentage_discount` 50.0 · `max_fixed_discount` 5000 DZD · `require_approval_above_threshold` true · `allowed_discount_types` [PERCENTAGE, FIXED].

### F.2 What actually exists

A single column: `financial_contracts.discount_amount NUMERIC(12,2)`, defaulting to 0, entered by hand, participating in exactly one invariant — `I-4: base − discount + fee ≥ 0`.

It has **no type** (percentage vs fixed is not recorded), **no reason** (BR-FIN-032 requires one), **no authorizing actor** (BR-FIN-032 requires one), **no threshold check** (BR-FIN-020), and **no approval workflow**. It is applied once at contract creation and never re-evaluated. Additionally, `discounts` appears verbatim in ADR-035's rejected-vocabulary list (`FINANCE_V1_1_DISCOVERY_REPORT:123`) — the *island* `FinancialDiscount` entity with its `apply_discount()` state guards and `FinancialDiscountApplied` event was retired.

So the discount story is: a rich designed model (T3), a fully coded island version (T4, rejected), and a surviving single scalar with none of the audit properties the business rules demand.

**SOURCE:** BR-FIN-019/020/021/032/036, P-FIN-02, ADR-035 rejected vocabulary
**STATUS:** **PARTIAL** (one untyped scalar) / **OPEN** (every discount *type*) / **REJECTED** (island machinery)
**CURRENT IMPLEMENTATION:** `discount_amount` field on `ContractForm`; displayed inside the contract total
**TARGET UX:** until a policy is ratified, the honest UX is what exists — a raw amount with no claim of policy. Do **not** add a discount-type dropdown that implies rules the system cannot enforce
**DEPENDENCY:** discount policy parameters are `POLICY_UNDEFINED` in the Master Scenarios register — **GOVERNANCE_REQUIRED**

---

# G. CONTRACT MODEL

| Aspect | Certified model | Evidence |
|---|---|---|
| Table | `financial_contracts` — id, school_id, **enrollment_id NOT NULL FK**, currency (DZD default), base_amount, discount_amount, registration_fee, status, created_at, version, tenant_id | live schema; ADR-035 §5 |
| Cardinality | **One contract per enrollment** (the anchor is the only link); a student with N enrollments has N contracts | ADR-035 §6 |
| Status | `contractstatus`: DRAFT → ACTIVE → COMPLETED · CANCELLED (terminal) | ADR-035 §5.3 |
| Creation | `CreateContract` → contract **ACTIVE** + first invoice **PENDING**, `amount = base − discount + fee`, `balance = amount` | FINANCE_V1_1_DISCOVERY:57 |
| Cancellation | 409 whenever **any** payment exists; ADR-040 amends this to allow cancellation when refunds cover the paid sums | FINANCE_V1_1_DISCOVERY:265; ADR-040 §D6 (refund-then-cancel ordering) |
| Money | `Numeric(12,2)` determinism throughout; no overpayment anywhere in the model | ADR-040 §52 |

**Divergence from the vision.** T3 defined a **Study Contract** created *reactively* by Finance in response to the Enrollment BC's `StudyContractRequested` event (BR-FIN-034, BD-011, ADR-010) — *"Finance creates Study Contract in response to StudyContractRequested"*. That subscriber was never built: FINANCE_BUSINESS_DISCOVERY itself records the status as *"Planned (Finance subscriber missing)"*. Today a contract is created by a human calling `POST /finance/contracts`. The academic and financial lifecycles are therefore **not coupled** — enrolling a student creates no financial obligation until someone remembers to create the contract. This is precisely the orphan-risk the registration wizard's failure path exposes (V3 UX reconstruction, P0-3).

**SOURCE:** ADR-035 §5; BR-FIN-008/034; BD-011
**STATUS:** **IMPLEMENTED** (manual creation) / **MISSING** (event-driven creation)
**CURRENT IMPLEMENTATION:** `ContractForm.tsx`, `ContractsList`, `ContractDetail`; wizard step 4
**TARGET UX:** surface "enrollment without contract" as an exception the operator can find — see §S
**DEPENDENCY:** an auto-creation subscriber would be BACKEND + GOVERNANCE (it changes when money is owed)

---

# H. INVOICE MODEL

| Aspect | Certified | Vision (T3) | Gap |
|---|---|---|---|
| Columns | id, school_id, contract_id, **number** (unique per contract), due_date, **amount**, **balance**, status, created_at, version, tenant_id | line items, discounts, payments, refunds as child collections | **no line items** |
| Status | `invoicestatus`: PENDING → PARTIALLY_PAID → PAID · CANCELLED | DRAFT → SENT → PARTIALLY_PAID → PAID · OVERDUE · CANCELLED · REFUNDED (7 states) | **DRAFT / SENT / OVERDUE / REFUNDED all missing** |
| Cadence | **One invoice issued once, at contract creation** | **BR-FIN-001: "Tuition is billed monthly. Each active enrollment generates one invoice per billing period"** | **This is the largest silent divergence in Finance — see GC-1** |
| Balance | `balance = amount − Σ payments`; derived transitions | same | **IMPLEMENTED** |
| Immutability | *"Historical payment and invoice records are never rewritten, never deleted; invoice totals never change"* | not stated | **IMPLEMENTED (stronger than vision)** |
| Overdue | none — `due_date` is stored and never acted upon | BR-FIN-013 OVERDUE transition + reminders + DelinquencyPolicy escalation | **MISSING** |

**The cadence divergence, stated plainly.** The documented product is a **monthly recurring billing system** (BR-FIN-001/003/006, `billing_period_days` 30, `payment_due_days` 15, pro-ration on mid-month activation, P-01 "monthly cycle start"). The built product is a **one-shot invoice per contract**. There is no scheduler, no billing period, no invoice generator, and no second invoice in the entire live database. Every downstream vision concept — outstanding, delinquency, reminders, year-closing, carry-forward — presupposes the monthly cycle and is therefore equally absent. This should not be characterised as "missing features"; it is a **different billing model**, and no document records the decision to change it.

**SOURCE:** ADR-035 §5.3; BR-FIN-001/003/006/013; P-FIN-01
**STATUS:** **WRONG MODEL** relative to documented intent — undecided, not ratified
**CURRENT IMPLEMENTATION:** `InvoicesList`, `InvoiceDetail`; 1 invoice live
**TARGET UX:** none until §R GC-1 is ruled on — building an "outstanding/aging" view on one-shot invoices would encode the divergence
**DEPENDENCY:** **GOVERNANCE_REQUIRED — billing cadence ruling (the single highest-value Finance decision outstanding)**

---

# I. PAYMENT ALLOCATION MODEL

| Aspect | Certified | Evidence |
|---|---|---|
| Table | `payments` — id, school_id, **invoice_id NOT NULL FK**, amount, method, reference (nullable), paid_at, version, tenant_id | live schema |
| Allocation | **None.** One payment settles exactly one invoice | no allocation entity; `payment_allocations` explicitly rejected (ADR-035 §4) |
| Cap | `amount ≤ balance` — **overpayment is impossible by construction** | FINANCE_V1_1_DISCOVERY:265; ADR-040 §52 |
| Mutability | **Write-once immutable**; no reversal, no edit, no delete | ADR-040 §39 |
| Methods | CASH · CHEQUE · CARD · BANK_TRANSFER · ONLINE · WALLET (all 6 ratified and live) | ADR-035 §5.3 — **supersedes BD-025 "cash only"** |
| Payer | **not recorded** | live schema |
| Refunds | `refunds` table live (contract_id, invoice_id, payment_id, amount, reason, status, return_method, external_reference, **idempotency_key**) | ADR-040 §15; **0 rows** |

**What the vision had that the implementation does not:** credit (BR-FIN-022, from overpayment — impossible here), credit transfer between enrollments on group change (BR-FIN-023/024), advance/multi-month payment (OQ-FIN-03, *"Unresolved"* even in the vision), and receipt-per-payment as an automatic consequence (BR-FIN-011 — today receipts are generated on demand through the ADR-045 engine, and printing is always manual per Q12).

**Refund scope, precisely.** ADR-040 ratifies **recording only**: *"REFUND RECORDING ONLY — record data… **NO actual money transfer in v1.1**"* (D4, ratification requirement RT-4). Full-refund default (D1), single-step authorization with no separate approve/execute (D2), free-text reason (D3), invoice status unchanged (D5). Partial refunds are *architecturally representable* but any partial-refund **policy engine** is out of scope. The cumulative cap (A-2) plus the idempotency key (A-7) prevent double-refund.

**One frontend inconsistency worth recording.** `frontend/src/api/financeFormat.ts:49` derives an `OVERPAID` status when `remaining < 0`. The backend cannot produce that state (`amount ≤ balance` is enforced), so the branch is unreachable — harmless, but it advertises a capability the model forbids.

**SOURCE:** ADR-035 §5; ADR-040 §D1–D6, RT-4, A-2/A-7
**STATUS:** **IMPLEMENTED** (single-invoice settlement, refund recording) / **REJECTED** (allocations, credits) / **MISSING** (payer, advance payment)
**CURRENT IMPLEMENTATION:** payment preview→confirm dialog in `StudentAccounts`; refund on `InvoiceDetail`; 1 payment, 0 refunds live
**TARGET UX:** keep the one-payment-one-invoice truth visible; never present a single "pay family total" action
**DEPENDENCY:** multi-invoice allocation is BACKEND + GOVERNANCE (it reopens rejected vocabulary)

---

# J. TEACHER COMPENSATION MODEL

**Finding: teacher compensation is undesigned. Not deferred-with-a-design — undesigned.** The reconstruction chain requested by the mission (Teacher → Assignment → Group → Teaching Period → Hours → Sessions Delivered → Compensation Rules → Salary) has **no documented link beyond the first two**, and the sole financial artifact in the entire system is one legacy column.

| Chain link | Documented? | Implemented? |
|---|---|---|
| Teacher | yes (`teachers` table; ADR-041) | **IMPLEMENTED** |
| Teacher Assignment → Group | yes (BD-005: Group owns Teacher Assignment) | `group_teacher_assignment` table exists, **0 rows, no API** — no teacher is visible on any group |
| Teaching Period | **not documented** | no |
| Teaching Hours | **not documented** | no |
| Sessions Delivered | lessons/sessions exist academically; **never linked to pay** | no |
| Compensation Rules | **not documented** | no |
| Salary | `teachers.salary` — a legacy column carried forward by ADR-041 §32 | column exists; **exposed in `TeacherDetail.tsx` to any `teachers.view` holder** |

### J.1 The mandated questions — all unanswerable

| Question | Answer |
|---|---|
| Hourly vs monthly vs contract? | **NOT DOCUMENTED.** One `salary` column implies monthly, but no document states it |
| What constitutes a payable teaching hour? | **NOT DOCUMENTED** |
| How are sessions counted for pay? | **NOT DOCUMENTED** |
| How do cancellations affect pay? | **NOT DOCUMENTED** |
| How do replacements affect pay? | **NOT DOCUMENTED** |
| How do teacher changes preserve historical calculations? | **NOT DOCUMENTED** (the general historical-preservation principle in ADR-044 exists, but was never applied to compensation) |
| Does group price affect teacher compensation? | **NOT DOCUMENTED**, and BR-FIN-035 gives Finance no price to read in the first place |
| Does compensation belong to Finance or future HR/Payroll? | **ANSWERED: HR/Personnel BC (future), not Finance** |

### J.2 The one clear governance answer

Three independent sources agree, and none of them is ambiguous:

- `TEACHING_BUSINESS_DISCOVERY.md:42` — *"Teacher identity, qualifications, **payroll** | HR / Personnel BC (future)"*
- `MVP_BUSINESS_SCENARIOS.md:151-153` — *"39. Teacher Payroll Allocation — **Planned**: HR/Payroll BC subscribes to `TeacherAssigned`… **Missing: HR/Payroll BC (not yet implemented)**"*
- `ADR-044` Phase-0 **Q16** — *"Workforce: Employee/Worker ≠ User Account… **HR/Payroll NOT authorized**"*, and the Master Matrix adds: *"the Employee-without-account decision does NOT authorize HR/payroll/employee CRUD"*

The Master Scenarios register closes it with an instruction: **K5 — *"Do NOT claim payroll is implemented."*** ADR-045 likewise creates no `payroll.*` permissions (`seed_identity_roles.py:119`: *"certificate.\*/qr.\*/payroll.\* are NOT created"*).

**Immediate role-appropriateness defect (already logged as V3 UX problem #6, restated here because it is a Finance-adjacent data exposure):** `TeacherDetail.tsx` renders `salary` behind `teachers.view` only. Teachers hold `teachers.view` in the canonical seed, so **a teacher can read colleagues' salaries.** This is the only place compensation data surfaces in the product, and it is ungated.

**SOURCE:** TEACHING_BUSINESS_DISCOVERY:42; MVP_BUSINESS_SCENARIOS:151-153; ADR-044 Q16; Master Scenarios K5/Q12; ADR-041 §32
**STATUS:** **NOT DOCUMENTED / DEFERRED / GOVERNANCE_REQUIRED (new BC)**
**CURRENT IMPLEMENTATION:** one legacy column, over-exposed
**TARGET UX:** **no Teacher Compensation surface belongs in the Finance workspace** — see §L
**DEPENDENCY:** an HR/Personnel BC (not authorized); separately, a salary-visibility ruling (permission split or removal) is a **P1 that needs no new BC**

---

# K. CASH / TREASURY MODEL

This is the conflict the mission anticipated. Presented as required — chronology first, no silent resolution.

### K.1 OLD DECISION (2026-07-28 → 08-04)

Cash handling was **fully specified and fully coded**:

- **FINANCE_BUSINESS_DISCOVERY** §4.2 — P-07 Cash Session Opening, P-08 Cash Payment During Session, P-09 Cash Session Closing (variance counted, audit triggered), P-10 Year Closing
- **BR-FIN-025 … BR-FIN-029** — sessions opened per shift, opening balance recorded, closing variance recorded, significant variance triggers audit, and critically **BR-FIN-029: *"All payments must be recorded within an open cash session"***
- **P-FIN-05 CashSessionPolicy** — `max_session_duration_hours` 12, `variance_threshold` 500 DZD, `require_opening_balance` true, `allow_negative_variance` false
- **Lifecycle** OPEN → RECEIVING_PAYMENTS → CLOSED → AUDITED → RECONCILED (6 states)
- **Implementation** — `CashSession` aggregate root, `CashMovement` child, `CashSessionRepository`, 5 commands (Open/RecordMovement/Close/Audit/Reconcile), INV-FIN-026 variance escalation closed in FIN-005A, `CashVarianceExceeded` event at FIN-EVT-16
- Ubiquitous Language defined **Cash Session**, **Cash Variance**, and **Float** as first-class terms

### K.2 SUPERSEDING DECISION (ADR-035, 2026-08-05, FROZEN)

- **R-2 CRITICAL** — the island was *"authored against a parallel divergent data model"*; `cash_sessions` was among **7 island tables with 0 rows in live PostgreSQL**
- **R-4 HIGH** — *"invented lifecycle (cash session / payment-request/status machines **absent from production**)"* → *"Lifecycle = production states only… island machines rejected"*
- Rejected vocabulary, verbatim: *"Cash management/session accounting, General Ledger, Accounting, Refund workflow, payment requests, credit transfers, receipts, discounts, billing contacts, cash movements, allocations — island-only fiction (0 production artifacts)"*
- Enforcement verified twice by live probe — BCMP-008R vocabulary gate (*"rejected terms… absent from runtime code"*) and BCMP_PROGRAM_CHECKPOINT_002 (*"`cash_session` — zero in `app/` outside finance docstrings stating retirement"*)

### K.3 CURRENT AUTHORITATIVE STATE

**There is no cash desk, no cashbox, no cash session, no treasury, and no expense concept in EduNova.**

- Master Matrix:185 — *"Cash session policy | ADR-035 | **REJECTED** (no production artifact)"*; :265 lists it under superseded decisions
- Master Scenarios **J7** — *"Cash session policy · SOURCE: ADR-035 — REJECTED · STATUS: **SUPERSEDED** · GAP: `GOVERNANCE_REQUIRED` if ever reintroduced"*
- ADR-040:218 re-affirms the boundary after refunds: *"It is not a reason to resurrect the rejected ledger island… certified Finance is a single AR book — **accounts receivable, not accounts recording**. Any future accounting capability requires a **separate ADR** — this ADR explicitly does not authorize it."*

**Two consequences that must be stated rather than glossed:**

1. **BR-FIN-029 is currently contradicted by design.** Payments are recorded with no session, no shift, no drawer, and no reconciliation. That is the certified behaviour, not a defect — but the business rule that forbids it has never been formally withdrawn, only orphaned with its island.
2. **Expenses are not "deferred" — they were never designed.** The terms `expense`, `treasury`, and `cashbox` return **zero** business-model hits across both repositories. Even the rejected island had no money-out concept apart from refunds and credit transfers. A "School Financial Center" covering outgoings is **greenfield**, with no vision document to recover.

### K.4 REQUIRED GOVERNANCE DECISION

| Decision needed | Gate |
|---|---|
| Does the school operate cashier shifts with drawer reconciliation? | Requires **fresh production evidence** (real MAS cash-handling practice), then Discovery, then its own ADR — the ADR-035 §13 discipline and Finance v1.1 R-10 (*"Reviving ANY rejected vocabulary requires fresh production evidence re-verified in Discovery"*) |
| Should the school record **expenses / money-out**? | **New capability family, no prior art.** Would be a new bounded context, not a Finance extension — ADR-035 confines Finance to AR |
| Does BR-FIN-029 stand or fall? | Must be explicitly withdrawn or reinstated; leaving it orphaned keeps a certified system in permanent nominal violation of a documented rule |

**SOURCE:** BR-FIN-025–029, P-FIN-05 (old); ADR-035 §R-2/R-4 (superseding); Master Matrix:185/265, Master Scenarios J7, ADR-040:218 (current)
**STATUS:** **REJECTED / SUPERSEDED**
**CURRENT IMPLEMENTATION:** none — correctly none
**TARGET UX:** **no Cash Desk or Expenses surface may be designed** on current authority
**DEPENDENCY:** production evidence → Discovery → new ADR

---

# L. PAYROLL BOUNDARY

**The boundary is unambiguous and should be treated as a hard architectural line: Finance = Accounts Receivable (money in, from enrollments). Payroll = money out, to staff — a different bounded context that does not exist and is not authorized.**

| Question | Answer | Source |
|---|---|---|
| Is payroll part of Finance? | **No.** Finance is *"a single AR book"* | ADR-035; ADR-040:218 |
| Where does it belong? | **HR / Personnel BC (future)** | TEACHING_BUSINESS_DISCOVERY:42; MVP scenario 39 |
| Is it authorized? | **No** — explicitly | ADR-044 Q16; Master Scenarios K5 |
| Do permissions exist? | **No** — `payroll.*` deliberately not created | `seed_identity_roles.py:119` |
| What would it need? | New BC → Discovery → ADR → Board authorization | BCMP Constitution §12 chain |

**Practical instruction for the Finance workspace design (§N):** a "Teacher Compensation" or "Payroll" tab must **not** appear in Finance, even as a disabled placeholder. Placing it there would assert a bounded-context ownership that three ratified documents deny.

---

# M. CURRENT IMPLEMENTATION GAP

Every business concept, classified. `IMPLEMENTED` · `PARTIAL` · `MISSING` · `WRONG MODEL` · `UX_ONLY` · `BACKEND_REQUIRED` · `GOVERNANCE_REQUIRED`.

### M.1 Core AR chain

| Concept | Classification | Note |
|---|---|---|
| Financial contract (enrollment-anchored) | **IMPLEMENTED** | certified BCMP-008 |
| Invoice (single, at contract creation) | **IMPLEMENTED** | but see monthly billing below |
| Payment (single-invoice, immutable, 6 methods) | **IMPLEMENTED** | certified |
| Refund (recording-only, idempotent, capped) | **IMPLEMENTED** | ADR-040 / BCMP-014; **0 rows — never exercised** |
| Receipt generation + download | **IMPLEMENTED** | ADR-045 T5; printing manual by design (Q12) |
| Tenant scoping + optimistic locking | **IMPLEMENTED** | ADR-027/028 |
| Student-account roll-up | **UX_ONLY** | client-side join over all contracts (growth risk R-03) |
| Derived financial status (Unpaid/Partial/Paid) | **UX_ONLY** | documented derivation in `financeFormat.ts`; backend has no status field |

### M.2 Pricing, discounts, billing cadence

| Concept | Classification | Blocking dependency |
|---|---|---|
| Group price ownership (BR-FIN-035) | **DESIGNED / MISSING** | BACKEND_REQUIRED (no price column) |
| PriceSnapshot | **DEFERRED** | approved-deferred BD-026 |
| Invoice line items (TUITION/BOOKS/MATERIALS/ACTIVITIES) | **MISSING** | BACKEND_REQUIRED |
| Monthly recurring billing (BR-FIN-001) | **WRONG MODEL** | **GOVERNANCE_REQUIRED — GC-1** |
| Pro-ration (BR-FIN-006) | **MISSING** | depends on cadence ruling |
| Book / materials / activities fees | **MISSING** | BACKEND + GOVERNANCE (Master Scenarios E2) |
| Discount amount (untyped scalar) | **PARTIAL** | — |
| Discount types, thresholds, approval, audit fields | **MISSING** | GOVERNANCE_REQUIRED (POLICY_UNDEFINED) |
| Sibling / family discount | **OPEN — undocumented** | §C |

### M.3 Party model

| Concept | Classification |
|---|---|
| Guardian as two text columns | **IMPLEMENTED** |
| Guardian as entity / multi-child link | **REJECTED** (ADR-033 R-4) |
| Family / Household / Family Account | **DOES NOT EXIST** in any tier |
| Billing contact / responsible payer | **REJECTED** (island) → **GOVERNANCE_REQUIRED** |
| Payer recorded on payment | **MISSING** |
| One payment across siblings | **MISSING — architecturally excluded** |

### M.4 Beyond AR

| Concept | Classification |
|---|---|
| Outstanding / overdue / delinquency | **MISSING** (depends on GC-1) |
| Credit / credit transfer | **REJECTED** (island) |
| Cash desk / session / treasury | **REJECTED / SUPERSEDED** (§K) |
| Expenses | **NEVER DESIGNED — GOVERNANCE_REQUIRED** |
| Teacher compensation / payroll | **GOVERNANCE_REQUIRED (new BC)** |
| Year closing / carry-forward | **MISSING** |
| Attendance-driven billing (BR-FIN-037) | **DEFERRED** (rejected consumed events) |

### M.5 Surfaces cross-check

| Surface | State |
|---|---|
| `/finance/accounts` (StudentAccounts) | student-first roll-up, per-contract cards, payment preview→confirm, DA formatting, bounded-search disclosure |
| `/finance/contracts` + `/new` + `/:id` | CRUD + cancel |
| `/finance/invoices` + `/:id` | list/detail + record payment + refund |
| `/receipts` + `/:id` | ADR-045 config/generate/download |
| Student 360 | per-enrollment contract link column (**not** a Finance tab — Blueprint §14 asked for a tab) |
| Registration wizard step 4 | contract + optional initial payment — **exceeds Blueprint §10** (4 steps, no payment); ruling still outstanding |
| Permissions | 9 `finance.*` codes live (contract_view/create/cancel, invoice_view/create, payment_view/record, refund_view/create) + 3 `receipt.*` |
| Roles | **3 roles exist: `School Admin`, `super_admin`, `Teacher`.** Finance codes granted 9/9 to School Admin and super_admin. **No Cashier role** — while FINANCE_BUSINESS_DISCOVERY §3 names Cashier as the *primary* Finance actor |

### M.6 Operational reality (live probe, read-only)

| Table | Rows |
|---|---|
| `financial_contracts` | **1** |
| `invoices` | **1** |
| `payments` | **1** |
| `refunds` | **0** |
| students / enrollments / groups | 20 / 22 / 7 |

**The entire Finance model has been exercised once.** Twenty students are enrolled; one has a contract. Refunds — certified, permissioned, and UI-complete — have never been executed. Any claim that Finance is "working" rests on a single transaction.

---

# N. TARGET FINANCE WORKSPACE

Information architecture only. No implementation.

### N.1 Bounded-context assignment first

The mission listed candidate concepts and warned they may not share a context. They do not:

| Concept | Belongs to | Verdict |
|---|---|---|
| Finance Home, Student Accounts, Contracts, Invoices, Payments, Refunds, Outstanding | **Finance (AR)** — certified | **IN** |
| Receipts | **Document Engine (ADR-045)**, rendered from Finance data | **IN, as a link** — never re-implement in Finance |
| Discounts | Finance owns the field; the *policy* is unratified | **IN as a field, OUT as a module** |
| **Family Accounts** | would require a party model that does not exist | **OUT — unbuildable (§B/§C)** |
| **Teacher Compensation, Payroll** | HR/Personnel BC (future, unauthorized) | **OUT (§L)** |
| **Cash Desk, Expenses** | rejected / never designed | **OUT (§K)** |

### N.2 Recommended IA (buildable on current source truth)

```
Finance
├── Student Accounts        [HOME]  student → contracts (never merged) → balance → [Add Payment] → receipt
├── Contracts                       list · create · detail · cancel
├── Invoices                        list · detail · record payment · record refund
└── Receipts →                      link into the ADR-045 Documents surface
```

Design constraints that follow from the audit, each traceable to a rule:

1. **Never merge a student's contracts into one balance.** Each contract is a separate enrollment obligation (§D). The current per-contract card design is correct and should be protected.
2. **Never present a "pay total" action** spanning invoices — one payment settles one invoice (§I).
3. **Never show a family or guardian balance.** No such figure has an owner (§B).
4. **Never display a price as if the system knows it.** Contract amounts are manual entry, not a price list (§E).
5. **Keep the derived status derivation documented in the UI code**, as `financeFormat.ts` already does — the backend has no status field.
6. **An "Outstanding" view is premature** until the billing-cadence ruling (GC-1): with one-shot invoices, "aging" would mean something different from what the vision documents mean by it.

### N.3 On the three-sibling UX from the mission brief

The requested Guardian → Child 1/2/3 → Family Total → Payment Allocation screen is **not supported by source truth** and cannot be designed responsibly today. Four independent blockers, each requiring its own governance decision:

1. No guardian identity to group by — guardian is a free-text string per student (§B)
2. No sibling-discount rule — the concept is a bullet with no content (§C)
3. No cross-invoice payment allocation — architecturally excluded (§I)
4. The only field evidence in the repository points the other way — *"three consecutive receipts (NOT one receipt for three siblings)"* (ADR-045 governance:15)

**Recommendation:** do not prototype this. If the school genuinely operates a family-account model, that is **new production evidence** and the correct response is a Discovery act, not a UI.

---

# O. ROLE → FINANCE MATRIX

| Role | Needs to see | Can do | Must NEVER see | Primary workflow | Handoff |
|---|---|---|---|---|---|
| **Receptionist** | student balance, what's owed and for what | record payment *if* granted finance codes; answer balance questions | teacher salary; other staff data | student lookup → balance → payment → receipt | → Cashier/Admin for contracts, refunds, cancellations |
| **Cashier** (documented primary Finance actor) | account list, per-contract balance, payment history, receipt | record payment, view/print receipt, create contract, record refund | payroll; teacher salary | search account → Add Payment → confirm → receipt | → Admin for cancellation and refund policy questions |
| **School Administrator** | everything AR; contract terms; refunds; exceptions | full `finance.*`; cancel contracts; authorize refunds | — | pulse → exceptions → resolve | → Super Admin for role/permission issues |
| **Guardian / Payer** | *(no portal exists — portal modules are Phase-2 DEFERRED)* | nothing | — | **N/A** | pays at the desk in person |
| **Academic Coordinator** | nothing financial | nothing | contract amounts, discounts, balances | — | → Finance when a family raises money questions |
| **Teacher** | nothing financial | nothing | student balances; **colleagues' salaries (currently leaked — §J)** | — | → Reception |
| **Super Admin** | role/permission design over the 9 finance codes | identity administration | — | provision roles | — |

**The seed gap, restated with its consequence.** FINANCE_BUSINESS_DISCOVERY §3 names **Cashier** as the front-desk actor who receives payments — the primary Finance persona in the original vision. The live system has three roles and none of them is Cashier. Every school must hand-assemble the role from a 91-code vocabulary, and there is no canonical definition of which 9 finance codes a cashier should hold (Master Scenarios: *"OPEN whether a canonical cashier role is needed — `GOVERNANCE_REQUIRED` if so"*).

---

# P. BUSINESS RULES

### P.1 Enforced today

| Rule | Enforcement |
|---|---|
| I-1…I-4 | contract total `base − discount + fee ≥ 0` (400) |
| Invoice numbering | unique per contract (`uq_invoice_number_per_contract`) |
| Payment cap | `amount ≤ balance` — overpayment impossible |
| Payment immutability | write-once; no edit/reverse/delete |
| Invoice immutability | totals never change; records never rewritten |
| Cancel guard | 409 if any payment exists (ADR-040: unless refunds cover) |
| A-2 refund cumulative cap | Σ refunds ≤ refundable per invoice (409) |
| A-7 refund idempotency | `(tenant_id, idempotency_key)`; replay returns the same record |
| Tenant scoping | `tenant_id` filter on every repository load |
| Single-writer | Finance never writes `enrollments`; Enrollment never writes finance tables |
| Currency | DZD default, `Numeric(12,2)` throughout |

### P.2 Documented but NOT enforced (T3 orphans)

BR-FIN-001 monthly billing · BR-FIN-002 price snapshot · BR-FIN-003 contractual study month · BR-FIN-004 book price · BR-FIN-006 pro-ration · BR-FIN-007 fee-type line items · BR-FIN-008/034 event-driven Study Contract · BR-FIN-011 receipt per payment (now on-demand) · BR-FIN-013/014/015 overdue and delinquency · BR-FIN-020 discount approval threshold · BR-FIN-021 scholarship · BR-FIN-022/023/024 credit and transfer · **BR-FIN-025–029 cash sessions (rejected — §K)** · BR-FIN-030/031/032/033 financial audit trail with actor and reason · BR-FIN-036 group discounts · BR-FIN-037/038 attendance-driven billing and freeze.

**Of 38 documented `BR-FIN-*` rules, roughly a quarter survive in enforced form.** The audit-trail rules (BR-FIN-030–033) deserve separate mention: the certified system records *what* changed via immutable rows and version tokens, but does **not** record *who* authorized a discount or *why* — the two fields BR-FIN-032 explicitly requires.

### P.3 Rejected vocabulary (must not reappear)

`billing_account` · `payment_request` · `cash_session` · `ledger_entry` · `credit_transfer` · `financial_discount` (entity) · `billing_contact` · `payment_allocation` · `receipt` (as a Finance-owned entity — receipts belong to ADR-045) · general ledger · double-entry · accounting.

---

# Q. CONFIGURATION

### Q.1 Configurable today

| Parameter | Where | Default |
|---|---|---|
| Currency | `financial_contracts.currency` | DZD |
| Base amount / discount / registration fee | contract creation, manual | 0 |
| Payment method | payment creation | one of 6 |
| Payment reference | payment creation | null |
| Invoice due date | contract creation | manual |
| Refund reason / return method / external reference | refund creation | free text |
| Receipt template + config | ADR-045 receipt configs | per tenant |

### Q.2 Designed but nonexistent — 7 policies, 31 parameters, 0 implemented

`BillingPolicy` (4: billing_period_days 30, payment_due_days 15, pro_rate_on_activation, auto_send_invoice) · `DiscountPolicy` (4) · `RefundPolicy` (4: full_refund_period_days 7, partial_refund_percentage 50.0, require_approval_above_amount 10000 DZD, max_refund_per_enrollment 1) · `DelinquencyPolicy` (4, deferred) · `CashSessionPolicy` (4, **rejected**) · `CreditPolicy` (3, deferred) · `AuditPolicy` (3).

**Note on RefundPolicy:** its parameters are the closest thing to a refund *policy* that exists — and ADR-040 deliberately did **not** adopt them (D1 full-refund default, no time-based tiers). The 7-day/50% structure is T3 vision, not ratified behaviour. Any UI hinting at time-based refund eligibility would be inventing policy.

### Q.3 Not configurable and not designed

Group price · fee catalog · sibling/family discount · installment plans · late fees · payment plans · cash drawer parameters · expense categories · compensation rates.

---

# R. GOVERNANCE CONFLICTS

Presented, not resolved.

| # | Conflict | Old position | Superseding position | Current authoritative state | Decision required |
|---|---|---|---|---|---|
| **GC-1** | **Billing cadence** | BR-FIN-001/003/006: monthly recurring invoice per active enrollment, pro-rated | *(none — no document records a change)* | One-shot invoice at contract creation | **YES — highest priority.** Is EduNova a monthly biller or a contract biller? Every outstanding/aging/delinquency capability depends on the answer |
| **GC-2** | **Group owns pricing** | BD-005 / BR-FIN-035 / FINANCE_BOUNDARY_REVIEW — restated in ADR-030, ADR-035, ADR-044 | none — the rule is repeatedly re-affirmed | Rule stands; **no price field exists anywhere** | **YES** — a rule with no implementation and no producer has been re-ratified four times without ever being built |
| **GC-3** | **Which artifact carries price** | BD-005: Group | ADR-044 Q7: Book Products **and** Packages may carry operational pricing, *while restating* Group ownership | Two candidate carriers, one ownership rule, zero implementations | **YES** — cannot design pricing UX without this |
| **GC-4** | **Cash session** | BR-FIN-025–029, P-FIN-05, coded `CashSession` aggregate | ADR-035 R-2/R-4: rejected, 0 production artifacts | Rejected; BR-FIN-029 orphaned and nominally violated | **YES** — withdraw BR-FIN-029 explicitly, or produce evidence and re-open |
| **GC-5** | **Guardian as entity** | ADMISSION_DOMAIN_SPEC / BOUNDARY_REVIEW: Entity, multiple children | ADR-033 R-4: rejected → embedded VO; ADR-037 R-9: "no guardian machinery" | Two text columns | **YES if any family capability is ever wanted** |
| **GC-6** | **Universal Person** | ARCHITECTURE_HISTORY Phase 3 records it as delivered | Same entry records rejection at BCMP-006 | No Person entity; `PersonId` is an unanchored kernel type | Informational — the history entry reads as self-contradicting to a new reader |
| **GC-7** | **Receipt per payment** | BR-FIN-011: *"A receipt is issued for every payment received"* | ADR-045: on-demand generation; printing always manual (Q12 OPEN) | Manual, per request | Minor — but the rule says "every" |
| **GC-8** | **Discount audit fields** | BR-FIN-032: must record authorizing actor and reason | ADR-035 rejected the `FinancialDiscount` entity that carried them | A bare amount with neither | **YES** — money reduced with no recorded reason is an audit gap |
| **GC-9** | **Sibling discount** | listed as a discount type | never specified | nothing | **YES if wanted** — currently OPEN with zero rule content |
| **GC-10** | **Refund semantics** | P-04: *"Refund is issued (cash returned to payer)"* | ADR-040 D4/RT-4: **recording only, no money movement** | Recording only | Resolved by ADR-040, but note the vision assumed actual cash return — operators may assume the same |
| **GC-11** | **Cashier role** | FINANCE_BUSINESS_DISCOVERY §3: Cashier is the primary Finance actor | — | 3 roles live, none is Cashier | **YES** — Master Scenarios marks it `GOVERNANCE_REQUIRED` |
| **GC-12** | **Payment methods** | BD-025 / BR-FIN-009: cash only | ADR-035: 6-method enum ratified | 6 methods | **Resolved** — recorded for completeness |

---

# S. P0 / P1 / P2

Recommendations for a future authorized act. **Nothing here is implemented by this audit.**

### P0 — decisions, not code

| # | Item | Why P0 |
|---|---|---|
| **P0-1** | **Rule on billing cadence (GC-1)** | Everything downstream — outstanding, aging, reminders, delinquency, pro-ration — is undesignable until this is settled, and the product currently diverges from its own documentation with no recorded decision |
| **P0-2** | **Rule on the guardian/payer model (GC-5)** | Blocks family accounts, sibling discounts, multi-child payment, and any "who actually pays" question. Also determines whether the guardian text columns are the permanent answer |
| **P0-3** | **Exercise the Finance model with realistic data** | 1 contract / 1 invoice / 1 payment / **0 refunds**. No demo, gate, or acceptance claim about Finance is honest at this volume — including the refund path, which is fully built and never run |
| **P0-4** | **Rule on the registration-wizard finance step** | The implemented step-4 payment exceeds Blueprint §10; ratify or revert (carried from the V3 UX reconstruction) |

### P1

| # | Item | Type |
|---|---|---|
| P1-1 | Canonical **Cashier** role in the seed (GC-11) | DATA/SEED + GOVERNANCE |
| P1-2 | **Salary visibility ruling** — `TeacherDetail` leaks salary to `teachers.view` holders (§J) | GOVERNANCE + small UX |
| P1-3 | Discount **reason + authorizing actor** (GC-8) | BACKEND + GOVERNANCE |
| P1-4 | Server-side student-account aggregation (client join, risk R-03) | BACKEND |
| P1-5 | Finance **tab** in Student 360 (Blueprint §14 asked for a tab; a link column shipped) | UX_ONLY |
| P1-6 | Surface **enrollments with no contract** as a findable exception (§G) | UX_ONLY |
| P1-7 | Withdraw or reinstate **BR-FIN-029** (GC-4) | GOVERNANCE (doc hygiene with real meaning) |

### P2

| # | Item |
|---|---|
| P2-1 | Group price field + `GroupPriceSet` producer — only after GC-2/GC-3 |
| P2-2 | Invoice line items / fee types — only after GC-1 |
| P2-3 | Outstanding & aging view — only after GC-1 |
| P2-4 | Remove the unreachable `OVERPAID` branch in `financeFormat.ts`, or document it as defensive |
| P2-5 | Book / materials / activities fees — `GOVERNANCE_REQUIRED` (Master Scenarios E2) |

### Explicitly NOT on any list

Cash desk · cash sessions · expenses · treasury · general ledger · payroll · teacher compensation · family accounts · credit transfers · installment plans. Each is either rejected (§K), unauthorized (§L), or unbuildable on the current party model (§B) — building any of them would violate a ratified decision.

---

# T. RECOMMENDED IMPLEMENTATION SEQUENCE

Governance-gated. Each stage is a separate authorized act; none may be started because the previous one finished.

| Stage | Act | Type | Gate to pass first |
|---|---|---|---|
| **0** | Board ruling on **billing cadence** (GC-1) and **guardian/payer model** (GC-2/GC-5) | Governance | this audit reviewed |
| **1** | **Seed realistic finance data** and run the AR chain end-to-end (contract → invoice → payment → receipt → refund) against real volume | Data + verification | Stage 0 need not block this — it validates what already exists |
| **2** | **Canonical Cashier role** + salary-visibility fix | Seed + UX | ruling on GC-11 and the salary question |
| **3** | Discount **reason/actor** capture (closes BR-FIN-032) | Additive backend + UX | GC-8 ruled |
| **4** | **Pricing source** — Group price field or ADR-044 Q7 Book pricing, then Finance *consumption* (never Finance ownership — BR-FIN-035) | ADR + backend | GC-2 **and** GC-3 ruled |
| **5** | **Billing cadence implementation** — only if Stage 0 chose monthly: billing period, generator, pro-ration, then invoice line items | New ADR (large) | Stage 0 + Stage 4 |
| **6** | **Outstanding / aging / delinquency** | Backend + UX | Stage 5 |
| **7** | **Family / payer model** — party identity, then multi-child grouping, then (only if ratified) sibling discount and cross-invoice allocation | Discovery + ADR | Stage 0 guardian ruling + fresh production evidence |
| **8** | **Cash handling** and **Expenses** — separate Discovery each, new BC for expenses | Evidence → Discovery → ADR | ADR-035 §13 discipline; not currently justifiable |
| **9** | **HR / Personnel BC** for teacher compensation and payroll | New BC, Board authorization | ADR-044 Q16 currently forbids |

**Sequencing rationale in one line:** stages 1–3 improve what is already certified and need almost no new governance; stages 4–6 are blocked behind pricing and cadence rulings; stages 7–9 each require evidence the repository does not currently contain.

---

## AUDIT CLOSING STATEMENTS

1. **The recovered Finance vision is roughly four times larger than the certified product.** Twelve business processes, 38 rules, 7 policies, and 5 lifecycles were specified; a single AR chain (contract → invoice → payment → refund) was certified. The reduction was deliberate and evidence-driven — ADR-035 rejected what had no production artifact — but it was never re-presented as a *product* decision, only as an architectural one. That is why the documentation still reads as though monthly billing, cash sessions, and family payers exist.

2. **The three-sibling scenario the mission asked to recover does not exist in the repository.** The nearest artifacts are a two-word bullet ("Sibling discount") and one piece of field evidence pointing the opposite way (three separate receipts). Nothing was invented to fill the gap.

3. **Finance's certified boundary is narrower than most readers assume.** It is accounts receivable — not accounting, not treasury, not payroll. ADR-040 re-stated this after adding refunds precisely because refunds look like an opening. They are not.

4. **The most consequential undecided question is billing cadence (GC-1)** — the documented product bills monthly, the built product bills once per contract, and no document records the change.

5. **The most consequential structural gap is the missing party model (§B).** Finance is anchored to enrollments, the UX is organised around students, and the people who actually pay are two nullable text columns.

**END — READ-ONLY AUDIT. No code, database, migration, seed, test, or permission was modified.**
