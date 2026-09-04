# EDUNOVA V3 — PRODUCT TRUTH RECONCILIATION

**Mode:** READ-ONLY / NO IMPLEMENTATION — nothing was modified by this act (verification block at the end).
**Date:** 2026-08-22 · **Launch target:** 5 September 2026 · **Acceptance gate:** 4 September 2026 (14 days out)
**Branch:** `feat/frontend-ux-01` @ `b506d9d` (working tree WIP, nothing staged)

**Primary inputs (used as indexes, not re-derived):**
`EDUNOVA_V3_PRODUCT_REBASELINE_AUDIT.md` · `EDUNOVA_V3_UX_RECONSTRUCTION.md` · `EDUNOVA_V3_FINANCE_DEEP_PRODUCT_AUDIT.md` · `EDUNOVA_UX_PRODUCT_BLUEPRINT_V2.md` (binding UX contract) · `EDUNOVA_UX_V2_GATE2_REPORT.md` · `EDUNOVA_UX_CORRECTION_GATE3_REPORT.md` · Registration / Finance / Schedule / Books implementation reports.
**Primary sources opened only to verify disputed facts:** Blueprint V2 §10 / §27 / §28 / §31, Gate-2 §P0-02, the Registration implementation report §J, ADR-033/035/037/040/041/044/045, `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md`, live PostgreSQL (read-only `SELECT`).

**Rule applied throughout:** contradictions are classified, never resolved. Current code is never promoted to product truth. Where two live sources disagree, the entry reads **CONFLICT — GOVERNANCE DECISION REQUIRED**.

---

# A. EXECUTIVE SUMMARY

**EduNova V1 is a reception-and-operations school ERP whose middle lifecycle is real and whose head, tail, and money-out edges are not.** The certified spine — student identity → registration → enrollment → group → schedule → attendance → assessment → accounts-receivable finance → documents — exists, is permission-gated, tenant-isolated, and largely matches the binding UX contract. Everything before it (prospect, placement, level decision) and everything outside accounts receivable (pricing engine, cash drawer, expenses, payroll, family billing) is either designed-and-unauthorized or was never designed at all.

**The three V3 audits agree on the shape of the product and disagree with the documentation, not with each other.** The rebaseline audit found the *governance layer is stale* — permission counts, books, the wizard, the schedule, and student accounts all shipped after the Aug-15 documents that still call them missing. The UX reconstruction found the *workflows are role-incoherent* — no teacher workspace, no canonical Receptionist/Cashier/Coordinator roles, one dangerous legacy screen. The Finance audit found the *business model is roughly a quarter of what was specified* — 38 documented `BR-FIN-*` rules, about a quarter enforced — and that the reduction was recorded as an architectural decision, never re-presented as a product decision. This reconciliation merges all three into one baseline and one conflict register.

**Ten areas were put to the test; four are settled, six are not.** Settled by ratified decision: the guardian model (two text columns on `students`, entity form explicitly rejected), teacher compensation (out of Finance, future HR BC, not authorized), cash/treasury (rejected island, reopen only on fresh evidence), and the books/academic model (ADR-044 Phase 2 shipped, sale excluded). Unsettled and blocking: **billing cadence** (documented monthly vs implemented one-shot, with no document recording the change), **pricing ownership** (a rule re-ratified four times and never implemented, with two candidate carriers), **discount policy** (every discount type is a name with no rule), **sibling/family billing** (the scenario does not exist in either repository), **the canonical role set** (three roles live; the primary Finance actor has no role), and **the registration payment step**.

**On the registration payment step the evidence is unambiguous and split.** Blueprint V2 §10 specifies four steps and states verbatim *"Step 4 does NOT collect payment — that is §14."* Gate 2 ratified a four-step wizard whose step-4 second CTA creates a *contract* (`POST /finance/contracts`). The shipped wizard has **five** steps and step 4 collects contract terms **and an optional initial payment** (`POST /finance/invoices/{id}/payments`, Registration implementation report §J). So contract creation in the wizard is **RATIFIED**; in-wizard payment collection is an **UNAUTHORIZED ADDITION** with no ratifying document anywhere. This audit neither retains nor removes it — it is conflict **CR-13**, and the owner rules.

**The single most consequential undecided question is billing cadence (CR-1).** Until it is answered, no Finance business rule beyond the existing AR chain can be implemented honestly: outstanding, aging, overdue, reminders, delinquency, pro-ration, and installments all presuppose a monthly cycle the built product does not have. The single most consequential *structural* gap is the missing party model: Finance is anchored to enrollments, the UX is organised around students, and the people who actually pay are two nullable text columns.

**Launch verdict.** V1 is launchable on 5 September **if** five P0 items land (legacy attendance route, wizard resume path, realistic seed data, the branch commit, and the CR-13 ruling) and **only** if the owner accepts the operating-model boundary in §Q — that on launch day the school cannot run its cash drawer, its expenses, its payroll, its price list, or a family account through EduNova. None of those are regressions; all of them are boundaries. They must be communicated before launch, not discovered on it.

---

# B. SOURCE AUTHORITY HIERARCHY

Every claim in this document carries one of these classifications.

| Class | Meaning | What it may do |
|---|---|---|
| **A — RATIFIED / AUTHORITATIVE** | Approved ADR, Board/ARB ratification, frozen governance decision | Binds implementation. Overrides B, C, D, E |
| **B — CURRENT IMPLEMENTATION FACT** | Verified in code, live schema, or live data | Describes what *is*. **Never** becomes A by existing |
| **C — HISTORICAL DECISION** | A real decision, still standing, made earlier | Binds until superseded |
| **D — SUPERSEDED** | Explicitly replaced by a later A | Historical record only. Must not be re-cited as intent |
| **E — PROPOSED** | Drafted, reviewed, not ratified | Cannot justify implementation |
| **F — OPEN / UNDECIDED** | Named in governance with no rule content | Blocks anything that depends on it |
| **G — CONFLICT** | Two live sources disagree, neither withdrawn | **Governance decision required.** Nothing downstream may be built |

### B.1 Repository tiers

| Tier | Artifacts | Class | Note |
|---|---|---|---|
| **T1** | `docs/architecture/adr/ADR-025…045`, root ADR-021/024, live PostgreSQL schema, identity permission seed | **A** | ADR-035 (Finance) and ADR-036 FROZEN; ADR-044/045 latest ratified |
| **T2** | `governance/` (30 docs): Master Matrix, Master School Operational Scenarios, Operational UX Blueprint, ADR-044/045 decision registers, Teacher Assignment ratification | **A** as decisions, **not** authorizations to build — the ADR-044 register states verbatim *"DECIDED ≠ IMPLEMENTED"* | Aug-15 vintage → **stale on 5 points**, see CR-8 |
| **T3** | `EDUNOVA_UX_PRODUCT_BLUEPRINT_V2.md` (§31 self-declares binding) | **A for UX only** | **Not** business-rule authority. Blueprint V1 is **D** |
| **T4** | Gate 2 / Gate 3 reports, implementation reports (`verification/`, 100+) | **B** + **E** | Report what was built and what was proposed; ratify nothing on their own |
| **T5** | `edunova-blueprint/` original product vision: FIN-000 discovery (12 processes, 38 `BR-FIN-*`, 7 policies), boundary reviews, `BUSINESS_DECISIONS.md`, ubiquitous language | **C / D** | Recovered intent, partly superseded, never wholesale withdrawn — the root cause of most conflicts below |
| **T6** | Rejected island code (FIN-003…007: BillingAccount, CashSession, PaymentRequest, LedgerEntry, CreditTransfer, FinancialDiscount) | **D** | Rejected for **zero production artifacts**, not for being bad ideas |
| **T7** | Frontend code | **B** | ~60 routes; the most recently changed layer and the least authoritative |

### B.2 Three precedence rules that decide most disputes here

1. **A later ADR supersedes an earlier product document.** ADR-035 supersedes the FIN-000 Finance vision on everything it names. It does **not** supersede what it never mentions — silence is not rejection. This is precisely why billing cadence is a conflict rather than a resolution.
2. **A UX blueprint cannot create or remove a business rule.** Blueprint V2 binds screens, navigation, and labels. It cannot authorize collecting payment, and it cannot forbid a rule an ADR ratifies.
3. **An implementation report is evidence, not authority.** That the wizard collects payment proves only that it does.

---

# C. CURRENT PRODUCT STATE

Class **B** throughout — verified facts, no interpretation.

### C.1 Capability snapshot

| Capability | Backend | API | Frontend | State |
|---|---|---|---|---|
| Students (Latin + optional Arabic) | ✅ | ✅ | ✅ | IMPLEMENTED |
| Admission requests (create/cancel/enroll/notes) | ✅ | ✅ | ✅ | IMPLEMENTED (pipeline states absent) |
| Enrollment 11-state lifecycle + assign/transfer | ✅ | ✅ | ✅ | IMPLEMENTED |
| Registration wizard `/intake/new` | composes | — | ✅ 5 steps | IMPLEMENTED (see CR-13) |
| Groups CRUD + lifecycle | ✅ | ✅ | ✅ | IMPLEMENTED (no teacher / price / schedule fields) |
| Teachers CRUD + lifecycle | ✅ | ✅ | ✅ | IMPLEMENTED |
| **Teacher→Group assignment** | ✅ domain + tables | ❌ | ❌ | **DOMAIN-ONLY**, 0 rows (deferred Q20) |
| Lessons lifecycle | ✅ | ✅ | ✅ | IMPLEMENTED |
| Schedule (weekly + group timetable) | ⛔ no scheduling BC | via lessons/sessions | ✅ client-derived | **INTERIM** |
| Attendance workspace | ✅ | ✅ | ✅ | IMPLEMENTED (+ legacy leak) |
| Assessments lifecycle + results | ✅ | ✅ | ✅ | IMPLEMENTED (UUID fallbacks) |
| Academic config (Curriculum/Level/Scope) | ✅ | ✅ | ✅ | IMPLEMENTED (ADR-044) |
| Books: source / product / package / versions | ✅ | ✅ | ✅ package-first | IMPLEMENTED (config only; **no sale**) |
| Finance AR: contract→invoice→payment→refund | ✅ | ✅ 9 codes | ✅ + Student Accounts | IMPLEMENTED |
| Receipts / templates / documents / certificates | ✅ | ✅ | ✅ | IMPLEMENTED (ADR-045) |
| Group pricing | ⛔ | ⛔ | ⛔ | DESIGNED, never built |
| Cash / treasury / expenses | ⛔ | ⛔ | ⛔ | REJECTED / never designed |
| Payroll / teacher compensation | ⛔ | ⛔ | ⛔ | FUTURE BC, not authorized |
| Placement / prospect pipeline | ⛔ | ⛔ | ⛔ | DESIGNED, scope OPEN |
| Level completion / promotion policy | ⛔ | promote endpoint | prompt-grade action | PARTIAL / OPEN |
| Identity + RBAC admin | ✅ | ✅ | ✅ super_admin | IMPLEMENTED |

### C.2 Live data (read-only probe)

| students | enrollments | groups | teachers | lessons | sessions | contracts | invoices | payments | refunds | teacher-assignments | source books | packages |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20 | 22 | 7 | 7 | 9 | 3 | **1** | **1** | **1** | **0** | **0** | 64 | 35 |

**Read this row before believing any readiness claim.** Twenty students are enrolled and one has a contract. The refund path is certified, permissioned, UI-complete, and has never been executed. The whole Finance model has been exercised once.

### C.3 Authorization surface

91 unique permission codes seeded · 9 `finance.*` + 3 `receipt.*` · **3 roles live: `School Admin`, `super_admin`, `Teacher`** · Teacher = 8 canonical codes · navigation fully permission-filtered in `AppShell.tsx`.

---

# D. RATIFIED PRODUCT TRUTH

What is class **A** *and* class **B** — ratified and built. This is the safe foundation; nothing here needs a decision.

| # | Truth | Authority |
|---|---|---|
| D-1 | Finance is **Accounts Receivable only** — a single AR book, not accounting, not treasury | ADR-035 (FROZEN), re-affirmed ADR-040 |
| D-2 | The financial obligation belongs to the **enrollment**; `financial_contracts.enrollment_id` is the only anchor | ADR-035 §4/§6 |
| D-3 | Finance is **single-writer** on its tables; it never writes `enrollments`, and Enrollment never writes finance | ADR-035 §6 |
| D-4 | Money is `Numeric(12,2)`, currency DZD; **overpayment is impossible** (`amount ≤ balance`) | ADR-035; ADR-040 |
| D-5 | Payments are **write-once immutable**; invoices and payments are never rewritten or deleted; invoice totals never change | ADR-040 |
| D-6 | 6 payment methods ratified (CASH/CHEQUE/CARD/BANK_TRANSFER/ONLINE/WALLET) — supersedes "cash only" | ADR-035 §5.3 over BD-025 |
| D-7 | Refunds are **recording-only** — no money movement, full-refund default, single-step authorization, cumulative cap, idempotency key | ADR-040 D1–D6, RT-4 |
| D-8 | **Guardian is not an entity** — applicant/guardian data are embedded value objects shaped to `students.guardian_name/guardian_phone`; "no guardian machinery" | ADR-033 R-4; ADR-037 R-9 |
| D-9 | **Group owns operational pricing; Finance reads, never sets** | BR-FIN-035, re-affirmed in ADR-030, ADR-035, ADR-044 Q7 |
| D-10 | **Cash sessions rejected** — island vocabulary retired, absence verified twice by live probe | ADR-035 R-2/R-4; BCMP-008R; PC-002 |
| D-11 | **Payroll/HR not authorized**; compensation belongs to a future HR/Personnel BC; `payroll.*` permissions deliberately not created | ADR-044 Q16; Master Scenarios K5; `seed_identity_roles.py` |
| D-12 | Attendance actor model: **Reception/Admission records, Teacher view-only**; corrections are rejected vocabulary | ADR-032 + ratified actor decision |
| D-13 | Academic hierarchy Subject → Program → Curriculum → Level → Package → Products; **Grammar Friends is a GRAMMAR_BOOK inside F&F**, never a program | ADR-044 Phase 2 + reclassification act |
| D-14 | Historical preservation: past events retain the configuration context that gave them meaning | ADR-044 Phase-0 register |
| D-15 | Tenancy: tenant-by-construction, tenant-scoped repositories, additive-only schema | ADR-027/028 |
| D-16 | Documents and receipts belong to the **ADR-045 engine**, not to Finance; printing is always manual | ADR-045 T5, Q12 |
| D-17 | UX contract: 8-zone nav, P0 = 6 workspaces, **zero new backend for P0**, package-first books, Arabic optional / RTL inputs only | Blueprint V2 §31 |

---

# E. OPEN DECISIONS

Class **F** — named somewhere in governance, with no rule content anywhere. These are not gaps in the code; they are gaps in the business definition.

| # | Open item | Where it is named | What is missing |
|---|---|---|---|
| E-1 | Sibling discount | one bullet in FIN-000 P-05 | rule, %, base, cap, stacking, approval — everything |
| E-2 | Early-payment / referral / promotional discount | FIN-000 P-05 list | same — names only |
| E-3 | Scholarship eligibility | BR-FIN-021 | mechanism stated ("applied as a discount"), eligibility never |
| E-4 | Discount approval thresholds | P-FIN-02 (4 params, never implemented) | ratification; marked `POLICY_UNDEFINED` |
| E-5 | Group-price determination inputs | Master Scenarios Q10 | how a price is arrived at |
| E-6 | Promotion / repeat parameters | Master Scenarios | policy; promotions are currently unguarded |
| E-7 | Placement / level-decision algorithm | Master Scenarios | the entire prospect pipeline scope |
| E-8 | Attendance thresholds, justified absence | POLICY_UNDEFINED register | parameters |
| E-9 | Delinquency / credit parameters | P-FIN-04, P-FIN-06 (deferred) | ratification — and they presuppose CR-1 |
| E-10 | Canonical Cashier role | Master Scenarios: *"OPEN whether a canonical cashier role is needed"* | decision + code set |
| E-11 | Canonical Coordinator / Receptionist roles | rebaseline §G | never named in governance at all |
| E-12 | Book sale / purchase history | Master Scenarios E2 | the whole capability family |
| E-13 | Salary visibility rule | not documented | who may see `teachers.salary` |
| E-14 | Legal guardian vs financial payer | **nowhere in either repository** | the distinction has never been drawn |

---

# F. CONTRADICTIONS

The consolidated conflict register. **Nothing here is resolved by this audit.** Each row states the two live positions and who must choose. CR-1…CR-14 are live; CR-15…CR-18 are recorded as already resolved so they are not re-litigated.

| # | Conflict | Position 1 | Position 2 | Class | Blocks |
|---|---|---|---|---|---|
| **CR-1** | **Billing cadence** | Monthly recurring invoice per active enrollment, 30-day period, 15-day due, pro-ration (BR-FIN-001/003/006, P-FIN-01) — class **C**, never withdrawn | One invoice, issued once at contract creation — class **B**, no document records the change | **G** | Outstanding · aging · overdue · reminders · delinquency · pro-ration · installments · **all Finance business rules beyond the current chain** |
| **CR-2** | **Pricing ownership vs existence** | "Group owns pricing, Finance consumes" re-ratified 4× (BD-005, BR-FIN-035, ADR-030, ADR-035, ADR-044 Q7) — class **A** | No price column on `groups`; no `GroupPriceSet` producer; contract amounts typed by hand — class **B** | **G** | Any pricing UX · invoice line items · PriceSnapshot |
| **CR-3** | **Which artifact carries the price** | BD-005: the Group | ADR-044 Q7: Book Products **and** Packages may carry operational pricing, *while restating* Group ownership | **G** | Same as CR-2 — cannot design without this |
| **CR-4** | **Cash session / BR-FIN-029** | BR-FIN-025–029 + P-FIN-05: no payment may be recorded outside an open cash session — class **C**, never formally withdrawn | ADR-035: cash sessions rejected; payments recorded with no session — class **A** | **G** (narrow) | Nothing operational — but a certified system sits in permanent nominal violation of a live business rule |
| **CR-5** | **Guardian as entity** | ADMISSION_DOMAIN_SPEC / BOUNDARY_REVIEW: Guardian is an Entity, "may have multiple children over time" — class **D** | ADR-033 R-4 / ADR-037 R-9: rejected → two text columns — class **A** | **D (resolved)** → becomes **G** the moment any family capability is wanted | Family accounts · sibling billing · payer identity |
| **CR-6** | **Sibling / family billing** | FIN-000 P-05 lists "Sibling discount"; Guardian may have multiple children | MAS field evidence: *"three consecutive receipts (NOT one receipt for three siblings)"*; architecture excludes cross-invoice allocation | **F + G** | Family account UX · shared payment · sibling discount |
| **CR-7** | **Discount audit fields** | BR-FIN-032: every discount must record the authorizing actor and reason — class **C** | The entity that carried them was rejected; a bare `discount_amount` survives — class **B** | **G** | Discount policy · financial audit completeness |
| **CR-8** | **Documentation currency (5 points)** | Aug-15 governance says: 56 permissions, books NOT implemented, no wizard, no schedule UI, no student finance hub | Aug-20/21/22 acts shipped all five; the seed holds **91** codes | **D (stale, needs append)** | Misdirects every future implementer and every role design |
| **CR-9** | **Cashier role** | FIN-000 §3 names Cashier the **primary** Finance actor — class **C** | 3 roles live, none is Cashier; finance codes granted only to School Admin + super_admin — class **B** | **F/G** | Finance staff onboarding |
| **CR-10** | **Teacher default workspace** | Governance J11 + Blueprint: the teacher sees "my day" | Teacher lands on a Dashboard mostly gated away and sees the whole school's schedule | **B gap, not a conflict** — the intended model is simply unbuilt | Teacher usability |
| **CR-11** | **Receipt per payment** | BR-FIN-011: a receipt is issued for **every** payment | ADR-045: on-demand generation, manual printing (Q12 OPEN) | **G** (minor) | Receipt workflow expectations |
| **CR-12** | **Refund semantics** | FIN-000 P-04: "cash returned to payer" | ADR-040 D4/RT-4: **recording only, no money movement** | **A resolves it** — but operators will assume the old meaning | Staff training, not code |
| **CR-13** | **Registration payment step** | Blueprint V2 §10: 4 steps, *"Step 4 does NOT collect payment"*; Gate 2 ratified a step-4 CTA creating a **contract** | Shipped wizard: **5 steps**, step 4 collects contract terms **and an optional initial payment** | **G** | See §F.1 — must be ratified or reverted before the 4-Sept gate |
| **CR-14** | **ADR-032 vs ADR-042** | Scenarios: attendance anchored to sessions, "no lesson bridge" | Sessions carry an optional lesson reference used by Schedule/GroupDetail | **D (display join only)** — the phrasing is stricter than the code | Doc clarity only |
| **CR-15** | Payment methods | BD-025 cash-only | ADR-035 6-method enum | **RESOLVED — A over C** | — |
| **CR-16** | Universal Person | ARCHITECTURE_HISTORY Phase 3 records it delivered | The same entry records its rejection at BCMP-006 | **RESOLVED — self-correcting, but reads as contradictory** | — |
| **CR-17** | Blueprint V1 vs V2 | V1 historical | V2 §31 self-declares binding | **RESOLVED — V2 binds** | — |
| **CR-18** | Legacy vs workspace attendance | Blueprint §13: the workspace is the only primary surface | Both routes live | **RESOLVED in intent; unfixed in code → P0-1** | — |

### F.1 CR-13 — the registration payment step, in full

Investigated explicitly because the brief demanded it.

| Element | Document | Verbatim / verified | Class |
|---|---|---|---|
| Step count | Blueprint V2 §10 | *"Route `/intake/new`, **4 steps** reusing existing contracts (no new DTO)"* | **A** |
| Step-4 content | Blueprint V2 §10 | *"Step 4 — Review & Finance **intent** (no payment yet)"* … *"**Step 4 does NOT collect payment — that is §14.**"* | **A** |
| Step-4 CTAs | Blueprint V2 §10 | `[Create enrollment → Go to Student 360]` · `[Create enrollment + create contract]` | **A** |
| Contract creation | Gate 2 §P0-02 | *"`POST /finance/contracts` (optional Step 4 second CTA)"* — endpoint verified, wizard approved as composition | **A (ratified)** |
| Navigation intent | Blueprint FLOW-01 | the second CTA routes to `/finance/contracts/new` **pre-filled** — hand off, don't inline | **A** |
| **What shipped** | Registration implementation report §J + wizard source | **5 steps**; step 4 = *"Course price (DA), Discount (DA), Registration fee (DA), Due date, **Amount paid now (DA), Payment method**"*, calling `POST /finance/contracts` **plus optional `POST /finance/invoices/{id}/payments`** | **B** |
| Ratifying document for in-wizard payment | — | **none found anywhere** | — |

**Classification.**
- Step-4 **contract creation** = **RATIFIED** (Blueprint §10 CTA + Gate 2). Inlining it rather than pre-filling `/finance/contracts/new` is a minor, defensible UX variance.
- Step-4 **payment collection** = **UNAUTHORIZED ADDITION**. Not ratified, not proposed in any reviewed document, and explicitly excluded by the binding contract.
- Overall: **CONFLICT — GOVERNANCE DECISION REQUIRED** (GD-8).

**What is at stake either way.** Ratifying it means the school takes money during registration, which matches how a walk-in desk actually behaves and shortens the acceptance-gate flow — but it puts a money-write inside a non-transactional wizard that already has no rollback, so a failure after payment leaves a paid invoice attached to a half-built registration. Reverting it means one extra hop to the Finance surface and full alignment with the contract. **This audit does not choose.** It notes only that if payment stays, the wizard's missing resume path (P0-3) stops being a nice-to-have.

---

# G. IDENTITY / GUARDIAN MODEL

### G.1 Authoritative model

```
students (row)
  ├── guardian_name   VARCHAR  -- free text, nullable
  └── guardian_phone  VARCHAR  -- free text, nullable
```

No `guardians` table. No `persons` table. No join table. No `payer_id`. No finance table references a student, a guardian, or a person.

### G.2 The six mandated questions

| Question | Answer | Class | Evidence |
|---|---|---|---|
| Is Guardian a separate entity? | **No.** Entity form explicitly rejected; guardian data is an embedded value object on the Admission side and two columns on the Student side | **A** | ADR-033 R-4; ADR-037 R-9 ("no guardian machinery") |
| Or are guardian fields kept on Student? | **Yes** — `guardian_name` + `guardian_phone`, and nothing else | **A + B** | live schema; `StudentForm.tsx` |
| Can one Guardian have multiple students? | **Not representable.** Two siblings carry two unrelated strings — no identity, no dedup, no link. The *vision* said yes (*"may have multiple children over time"*), and that is class **D** | **A** | ADMISSION_BOUNDARY_REVIEW:43 (superseded) |
| Is there a Family Account? | **No — and there never was.** `family`, `household`, `family account` return **zero** business-model definitions across both repositories; the only recurring token is the unrelated phrase "permission family" | **A (absence verified)** | exhaustive search, Finance audit §B |
| Is there a Responsible Payer? | **No.** `BillingContact` was island vocabulary, rejected with 0 production artifacts. The payer is not recorded on any payment | **A (rejected) + B** | ADR-035 §4; live `payments` schema |
| Is legal guardian different from financial payer? | **Never distinguished in any document, in either repository.** This is not a gap in the code — it is a gap in the business definition | **F** | E-14 |

### G.3 Decision matrix

| Concept | Authority | Evidence | Current State | Target State | Status | Decision Required | V1? | Dependency |
|---|---|---|---|---|---|---|---|---|
| Guardian as two text columns | A | ADR-037 R-9 | implemented | unchanged | **RATIFIED / IMPLEMENTED** | no | **YES** | — |
| Guardian as entity | D | ADR-033 R-4 | rejected | — | **REJECTED** | only if a family capability is wanted | no | GD-2 |
| Family / Household account | — | absent everywhere | none | none | **DOES NOT EXIST** | yes, if ever wanted | **NO** | GD-2 + fresh evidence |
| Responsible payer | D → F | ADR-035 rejected list | none | undefined | **REJECTED → OPEN** | **YES (GD-2)** | **NO** | party model |
| Payer recorded on payment | — | live schema | none | undefined | **MISSING** | yes | **NO** | GD-2 |
| Multiple guardians per student | — | never documented | none | undefined | **NOT DOCUMENTED** | yes, if wanted | **NO** | GD-2 |

**Instruction that follows:** no Family Account was invented here, and none may be built. The two columns are the whole party model in V1.

---

# H. SIBLING / FAMILY BILLING

The brief listed six candidate mechanisms. Each is tested against source truth.

| Option | Supported? | Evidence |
|---|---|---|
| **A. Independent invoices per student** | **YES — the only supported mechanism, and it is what exists.** One contract per enrollment, one invoice per contract, one payment per invoice | live schema; ADR-035 §4/§6; **plus MAS field evidence: *"three consecutive receipts (NOT one receipt for three siblings)"*** |
| **B. One family invoice** | **NO.** `invoices.contract_id` is a single FK to one enrollment-anchored contract. No invoice can span two children | live schema |
| **C. Shared payment allocation** | **NO — architecturally excluded.** `payments.invoice_id` is a single non-null FK; `payment_allocations` sits in ADR-035's rejected-vocabulary list | ADR-035 §4 |
| **D. Family discount** | **DOES NOT EXIST** — the term appears nowhere in either repository | exhaustive search |
| **E. Sibling discount** | **OPEN.** One bullet ("- Sibling discount") in FIN-000 P-05. No rule, no percentage, no base, no cap, no owner, no trigger, no approval path | FINANCE_BUSINESS_DISCOVERY:95 |
| **F. Another documented mechanism** | **None found.** The nearest artifact is admission-side (*"Guardian… can be shared across multiple AdmissionRequests"*) — and it was rejected | ADMISSION_DOMAIN_SPEC:540 (class **D**) |

**STATUS = OPEN.** No percentage is proposed. The generic `DiscountPolicy` ceilings (50% / 5000 DZD) are *not* sibling-specific and were never implemented.

**Four independent blockers stand between EduNova and any family-billing UX**, each needing its own decision: (1) no guardian identity to group by; (2) no sibling-discount rule; (3) no cross-invoice allocation; (4) the only empirical evidence in the repository points the other way. **Recommendation: do not prototype it.** If the school genuinely runs family accounts, that is *new production evidence* and the correct response is a Discovery act, not a screen.

---

# I. FINANCE MODEL

### I.1 The certified chain

```
enrollment ──▶ financial_contract ──▶ invoice ──▶ payment
 (owner:          (Finance,            (1 per        (1 per invoice,
 Enrollment)       single-writer)       contract,     immutable, ≤ balance)
                                        at creation)      ├──▶ refund (recording-only)
                                                          └──▶ receipt (ADR-045 engine)
```

### I.2 Billing cadence — CR-1 in full

| | Documented (class C) | Implemented (class B) |
|---|---|---|
| Trigger | monthly cycle start, or enrollment activation mid-month | contract creation, once |
| Rule | BR-FIN-001: *"Each active enrollment generates one invoice per billing period"* | one invoice, ever |
| Period | `billing_period_days` 30 | none |
| Due | `payment_due_days` 15 | `due_date` typed by hand, never acted upon |
| Pro-ration | BR-FIN-006 for mid-month activation | none |
| Overdue | BR-FIN-013 → OVERDUE → reminders → DelinquencyPolicy | no OVERDUE state exists |
| Evidence of a decision to change | **none — no document records it** | — |

**This is not "missing features." It is a different billing model**, and every downstream absence (outstanding, aging, reminders, delinquency, year-closing, carry-forward) is a consequence of it rather than an independent gap. **BLOCK: no Finance business-rule implementation may proceed until GD-1 is answered.**

### I.3 Finance decision matrix

| Concept | Authority | Evidence | Current State | Target State | Status | Decision Required | V1? | Dependency |
|---|---|---|---|---|---|---|---|---|
| Contract (enrollment-anchored) | A | ADR-035 §5 | implemented | unchanged | **RATIFIED / IMPLEMENTED** | no | **YES** | — |
| Invoice (single, at creation) | B under A | live schema | implemented | **undecided** | **CONFLICT (CR-1)** | **YES (GD-1)** | **YES as-is** | GD-1 |
| Monthly recurring billing | C | BR-FIN-001 | absent | undecided | **WRONG_MODEL / CONFLICT** | **YES (GD-1)** | **NO** | GD-1 |
| Payment (1 invoice, immutable) | A | ADR-035 | implemented | unchanged | **RATIFIED / IMPLEMENTED** | no | **YES** | — |
| Refund (recording-only) | A | ADR-040 | implemented, **0 rows** | exercised | **IMPLEMENTED / UNPROVEN** | no | **YES** | P0 seed data |
| Receipt | A | ADR-045 T5 | implemented | unchanged | **IMPLEMENTED** | no | **YES** | — |
| Student-account roll-up | A (UX) | Blueprint §14 | client join | server aggregation | **UX_ONLY / PARTIAL** | no | **YES as-is** | P1 backend |
| Derived financial status | B | `financeFormat.ts` | client-derived, documented | unchanged | **UX_ONLY** | no | **YES** | — |
| Outstanding / aging / delinquency | C | BR-FIN-013/014/015 | absent | undecided | **MISSING** | **YES (GD-1)** | **NO** | GD-1 |
| Credit / credit transfer | D | ADR-035 rejected | absent | — | **REJECTED** | no | **NO** | new ADR |
| Study Contract auto-creation on enrollment | C | BR-FIN-008/034, BD-011 | manual only; subscriber never built | undecided | **MISSING** | yes | **NO** | GD-1 + backend |
| Invoice line items (fee types) | C | BR-FIN-007 | one scalar | undecided | **MISSING** | yes | **NO** | GD-1 |
| Cancellation → refund process manager | D | BD-027 deferred; ADR-040 out of scope | absent | — | **DEFERRED** | no | **NO** | separate ADR |

### I.4 One code note

`financeFormat.ts:49` derives an `OVERPAID` status when `remaining < 0`. The backend cannot produce that state (`amount ≤ balance` is enforced), so the branch is unreachable. Harmless, but it advertises a capability the model forbids — P2 cleanup, not a defect.

---

# J. PRICING / DISCOUNT MODEL

### J.1 The chain, documented vs built

```
DOCUMENTED (class C/A):
Program → Curriculum → Level → Group ──owns price──▶ [read at invoice time]
   ──▶ PriceSnapshot (deferred) ──▶ Invoice line items (TUITION/BOOKS/MATERIALS/ACTIVITIES) ──▶ Payment

BUILT (class B):
… → Level → Group   (no price anywhere)
Human types 3 numbers ──▶ contract.base_amount / discount_amount / registration_fee
                     ──▶ invoice.amount = base − discount + fee   (one scalar)
```

**Not one link of the documented chain exists.** Prices are not group-level (no column), not policy-driven (no engine), and not snapshot-based (deferred) — they are **contract-level literals typed by a human**, the one option the design documents never proposed. Consequence: the school's price list lives in the operator's head; two contracts for the same level can differ silently with no audit trail and no rule violated.

### J.2 Fee ownership

| Fee | Documented owner | Built location | Status |
|---|---|---|---|
| Tuition | Group price → invoice line TUITION | `contract.base_amount`, manual | **WRONG_MODEL** |
| Registration fee | *undocumented anywhere* | `contract.registration_fee` | **IMPLEMENTED, unsourced** |
| Discount | Finance, under DiscountPolicy | `contract.discount_amount`, manual, untyped | **PARTIAL** |
| Books | Group Book Package (BR-FIN-004); ADR-044 Q7 permits Product/Package pricing | nowhere | **MISSING / GOVERNANCE_REQUIRED** |
| Materials | invoice line MATERIALS (BR-FIN-007) | nowhere | **MISSING** |
| Activities | invoice line ACTIVITIES (BR-FIN-007) | nowhere | **MISSING** |
| Other fees | undefined | nowhere | **NOT DOCUMENTED** |

**PriceSnapshot belongs to Finance** (BD-026: *"Finance will own a PriceSnapshot value object that records Group price at invoice creation time"*), is **approved-deferred**, and is meaningless until a price producer exists. **Do not duplicate pricing logic in the frontend** — the frontend must never compute or store a price; `financeFormat.ts` correctly formats and sums only.

### J.3 Discounts — every documented concept

| Discount | Rule | Owner | Configuration | Calculation point | Historical snapshot | Status |
|---|---|---|---|---|---|---|
| Sibling | **none** | unassigned | none | unspecified | unspecified | **OPEN** |
| Family | *term absent* | — | — | — | — | **DOES NOT EXIST** |
| Early payment | **none** (name only) | Finance | none | unspecified | unspecified | **OPEN** |
| Registration discount | *not a documented concept* — only a registration **fee** exists | — | — | — | — | **NOT DOCUMENTED** |
| Manual | percentage **or** fixed; approval above threshold (BR-FIN-019/020) | Finance | P-FIN-02, 4 params, never implemented | invoice / billing setup | BR-FIN-032 requires actor + reason | **PARTIAL** — scalar only: no type, no reason, no actor, no threshold |
| Scholarship | *"applied as a discount"* (BR-FIN-021) — mechanism only | Finance | none | invoice time | unspecified | **OPEN** |
| Promotion / referral | **none** (names only) | Finance | none | unspecified | unspecified | **OPEN** |
| Group-defined discounts | BR-FIN-036: Finance never defines them; Group may (future) | Group | none | — | — | **DEFERRED** |

**CR-7 restated:** BR-FIN-032 requires every discount to record its authorizing actor and reason. The entity that carried those fields was rejected with the island; the surviving column carries neither. Money is reduced today with no recorded reason — an audit gap, not merely a missing feature.

---

# K. TEACHER / COMPENSATION BOUNDARY

### K.1 The chain

| Link | Documented? | Built? |
|---|---|---|
| Teacher | yes (ADR-041, `teachers`) | **IMPLEMENTED** (7 rows) |
| Assignment → Group | yes (BD-005: Group owns Teacher Assignment) | tables + domain exist, **0 rows, no API, no UI** |
| Teaching Period | **no** | no |
| Sessions → payable hours | sessions exist academically; **never linked to pay** | no |
| Teaching Hours | **no** | no |
| Compensation rules | **no** | no |
| Payroll | named as a future BC | **no** |

### K.2 The mandated questions

Hourly vs monthly vs other — **not documented** (one `salary` column implies monthly; no document says so). Payable-hour definition — **not documented**. Session counting — **not documented**. Cancellation treatment — **not documented**. Replacement treatment — **not documented**. Historical preservation of past calculations — **not documented** (the general ADR-044 principle exists but was never applied here). Relationship to group price — **not documented**, and BR-FIN-035 leaves Finance no price to read anyway.

### K.3 The one clear answer

Three independent sources agree and none is ambiguous: compensation belongs to a **future HR/Personnel BC**, not Finance (`TEACHING_BUSINESS_DISCOVERY:42`; `MVP_BUSINESS_SCENARIOS` #39 *"Missing: HR/Payroll BC"*; ADR-044 Q16 *"HR/Payroll NOT authorized"*). Master Scenarios K5 closes it with an instruction: ***"Do NOT claim payroll is implemented."*** ADR-045 deliberately creates no `payroll.*` permissions.

**V1 verdict: NO PAYROLL. Classify FUTURE / GOVERNANCE_REQUIRED.** A "Teacher Compensation" tab must not appear in the Finance workspace even as a disabled placeholder — placing it there would assert an ownership three ratified documents deny.

### K.4 Two live defects, separate from the boundary

1. **`TeacherDetail.tsx` exposes `salary` to any `teachers.view` holder** — and Teacher holds `teachers.view` in the canonical seed, so **teachers can read colleagues' salaries**. This is the only place compensation data surfaces in the product and it is ungated. **P1, needs a ruling (permission split or removal), needs no new BC.**
2. **Teacher→Group assignment is invisible** — the coordinator's core staffing job is impossible in the product, and nobody can answer "who teaches Group A?" except lesson by lesson. Domain and tables are done; the API exposure is a small authorized act.

---

# L. CASH / TREASURY BOUNDARY

| Stage | Content |
|---|---|
| **OLD MODEL** (class C→D) | Fully specified *and* fully coded: BR-FIN-025–029, P-FIN-05 (`variance_threshold` 500 DZD, `max_session_duration_hours` 12), 6-state lifecycle OPEN→RECEIVING_PAYMENTS→CLOSED→AUDITED→RECONCILED, `CashSession` aggregate + `CashMovement` + 5 commands + `CashVarianceExceeded`, and the Ubiquitous Language terms Cash Session / Cash Variance / Float |
| **SUPERSEDING DECISION** (class A) | ADR-035 R-2/R-4 — the island was authored against a parallel data model; `cash_sessions` was one of 7 island tables with **0 rows in live PostgreSQL**. Rejected vocabulary: cash management/session accounting, general ledger, accounting, payment requests, credit transfers, receipts, discounts, billing contacts, cash movements, allocations |
| **CURRENT AUTHORITATIVE STATE** | **No cash desk, no cashbox, no cash session, no treasury, no expense concept exists.** Master Matrix:185 "REJECTED"; Master Scenarios J7 "SUPERSEDED · GOVERNANCE_REQUIRED if ever reintroduced"; ADR-040:218 *"certified Finance is a single AR book — accounts receivable, not accounts recording… this ADR explicitly does not authorize it"*. Absence verified twice by live vocabulary probe |
| **V1 STATUS** | **OUT.** Not a gap against ratified intent — a boundary |
| **REOPEN CONDITION** | Fresh production evidence (real cash-handling practice) → Discovery → its own ADR. ADR-035 §13 discipline; Finance v1.1 R-10: *"Reviving ANY rejected vocabulary requires fresh production evidence re-verified in Discovery"* |

**Two things that must not be glossed.** (1) **BR-FIN-029 is currently contradicted by design** — payments are recorded with no session, no shift, no drawer. That is the certified behaviour, but the rule forbidding it was never formally withdrawn, only orphaned with its island (CR-4). (2) **Expenses were never designed** — `expense`, `treasury`, `cashbox` return **zero** business-model hits in either repository. Even the rejected island had no money-out concept beyond refunds and credit transfers. A "school financial center" covering outgoings is **greenfield**, with no vision document to recover, and would be a **new bounded context**, not a Finance extension.

**Do not resurrect the rejected CashSession architecture.** If cash handling is ever wanted, it starts from evidence, not from the retired code.

---

# M. RBAC / ROLE WORKSPACES

### M.1 Two different gaps, deliberately separated

- **Missing roles** (no seeded role object exists): Receptionist, Cashier, Academic Coordinator. Every school hand-assembles them from 91 codes.
- **Missing permissions** (no code exists for a needed action): identity administration (gated by the `super_admin` systemRole instead — the only role-name gate in the frontend, by design); salary visibility (no code splits it from `teachers.view`).

These need different fixes. A seed act solves the first; a permission-vocabulary decision solves the second — and new permission vocabulary is currently on the do-not-build list.

### M.2 Role model

| Role | Seeded? | Primary workspace | Primary tasks | Visible data | Write actions | Restricted (must never see) | Handoffs |
|---|---|---|---|---|---|---|---|
| **Receptionist** | **NO — custom role only** | Reception cockpit `/reception` | greet walk-ins, register, answer "what does X owe?", record attendance, answer "when is X's class?" | students, admissions, enrollments, groups, schedule, balances | create student/enrollment, assign/transfer group, **record attendance** (ratified actor), payment *if granted* | teacher salary; staff HR data | → Finance (contracts/refunds) · → Coordinator (no group for a level) · → Admin (roles) |
| **Teacher** | YES (8 codes) | **none exists** — lands on a mostly-gated Dashboard. Intended: Schedule filtered to "my lessons" | see today's classes, open lesson, start/complete/note, view rosters | own lessons, groups (blocked), attendance **view-only**, student names | lesson lifecycle, notes | **student balances; colleagues' salaries (currently leaked)**; attendance writes (403 verified) | ← Reception (attendance) · → Coordinator (assessments) |
| **Cashier** | **NO — and this is the primary Finance actor in the original discovery** | Student Accounts `/finance/accounts` | look up balance, take payment, hand over receipt, occasionally contracts and refunds | accounts, contracts, invoices, payments, receipts | record payment, create contract, record refund, generate receipt | payroll; teacher salary; academic configuration | → Admin (cancellation, refund policy) |
| **Academic Coordinator** | **NO** | Academic Catalog `/academics/catalog` | verify level→package→books, configure curricula/levels/scopes, plan assessments, **staff groups (cannot)** | catalog, levels, packages, books, assessments | academic configuration, assessments | student financial data | → Teachers · → Reception (open groups) |
| **School Administrator** | YES (full 91) | Dashboard (operational pulse) | morning pulse, resolve exceptions, configuration, role design | everything operational | everything operational | identity administration (Super Admin only) | → Super Admin (identity) |
| **Super Admin** | YES | Dashboard + Administration | tenant/user provisioning, role design, permission audit | everything + identity | identity CRUD, role/permission assignment | — | — |
| **Guardian / Payer** | **N/A** | **no portal exists** — portal modules are P2/deferred | pays at the desk in person | — | — | — | — |

### M.3 Design rule

**Do not build a generic dashboard for every role.** The product should route the authenticated persona to its workspace: Receptionist → Reception, Cashier → Student Accounts, Coordinator → Catalog, Teacher → Schedule ("my lessons"), Admin/Super Admin → Dashboard. Reception, Student Accounts, and Catalog already exist and already behave as homes; **the teacher's home is the one genuine hole** (CR-10), and it needs no backend — `GET /lessons?teacher_id=` already exists.

### M.4 RBAC decision matrix

| Concept | Authority | Evidence | Current State | Target State | Status | Decision Required | V1? | Dependency |
|---|---|---|---|---|---|---|---|---|
| Permission-gated nav | A | Blueprint §31; `AppShell.tsx` | implemented | unchanged | **RATIFIED / IMPLEMENTED** | no | **YES** | — |
| 91-code vocabulary | B | seed | implemented | unchanged | **IMPLEMENTED** (docs say 56 — CR-8) | no | **YES** | doc sync |
| Canonical Cashier role | F | Master Scenarios "OPEN" | absent | seeded role | **OPEN** | **YES (GD-5)** | **YES if ruled** | seed act |
| Canonical Receptionist / Coordinator | — | not named in governance | absent | seeded roles | **MISSING** | **YES (GD-5)** | **YES if ruled** | seed act |
| Teacher "my lessons" home | E | governance J11 + Blueprint | absent | default filter | **MISSING (UX_ONLY)** | no | **YES — recommended** | none (endpoint exists) |
| Salary visibility split | — | undocumented | leaked to `teachers.view` | ruled | **OPEN + DEFECT** | **YES (GD-6)** | **YES (fix)** | ruling |
| Guardian / payer portal | D | P2 deferred | absent | — | **DEFERRED** | no | **NO** | party model |

---

# N. CORE OPERATIONAL WORKFLOWS

| # | Workflow | Current | Intended | Gap | Business-rule gap | UX gap | Backend gap | Pri | V1/V2 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **Registration** | 5-step wizard `/intake/new`, real endpoints, honest per-step failure | Blueprint §10: **4 steps, no payment**, resume path | payment step unratified (CR-13); **no rollback, no resume** | payment-at-registration undecided | resume affordance; package at review | rollback (governance) | **P0** | V1 |
| 2 | **Admission** | list/form/detail, create/cancel/enroll/notes | intake pipeline INQUIRY→WAITING→…→CONFIRMED | pipeline absent (scope OPEN); no forward trace after Enroll | pipeline states undefined | "View enrollment" link | pipeline BC | P1 | V1 (link) / V2 (pipeline) |
| 3 | **Enrollment** | 11-state lifecycle, assign/transfer UI, cross-student list | thin exception-finding list | Promote uses prompt-grade input; promotion policy-unguarded | promotion/repeat parameters OPEN | drawer + level picker | — | P1/P2 | V1 |
| 4 | **Group assignment** | assign/transfer from Student 360 | same + teacher visible on the group | **no teacher on any group** | — | Group "Teacher" section | **assignment API unexposed (Q20)** | **P0/P1** | V1 if authorized |
| 5 | **Schedule** | client weekly Sat-first view over lessons+sessions, filters, attendance handoff | interim per Blueprint §12; the full scheduling BC is separate and unauthorized | caps at 100 lessons/week (9 live); no teacher default filter; session not pre-filled on handoff | — | "my lessons"; truncation notice | `?from=&to=` server filter | P1 | V1 (interim) / V2 (BC) |
| 6 | **Attendance** | workspace (names, mark-all, beforeunload guard) **+ legacy `/attendance` UUID screen still routed** | workspace only | **legacy route = wrong-student risk** | corrections = rejected vocabulary | retire/redirect legacy | bulk atomic save (P1, if authorized) | **P0** | V1 |
| 7 | **Finance** | AR chain + Student Accounts, DA money, derived status, preview→confirm | student-first AR + Finance **tab** in 360 | exercised **once**; client-join roll-up; no pricing source | **CR-1 cadence; CR-2/3 pricing; CR-7 discount audit** | Finance tab in 360 | server aggregation | **P0 (data)** / P1 | V1 |
| 8 | **Receipt** | generate/list/download/config, manual print | same | — | BR-FIN-011 "every payment" vs on-demand (CR-11) | — | — | P2 | V1 |
| 9 | **Teacher workflow** | none — HR-style CRUD + salary leak | "my day": my lessons, my groups, read-only attendance | **broken as a workflow** | — | my-lessons default; salary rule | groups need the assignment API | **P1** | V1 (my lessons) |
| 10 | **Academic Catalog** | package-first drilldown, in-memory state | route-driven with breadcrumbs, Package→Units→Lessons | refresh/deep-link loses position | — | routes + breadcrumbs | — | P1/P2 | V1 (as-is) |
| 11 | **Books / Packages** | 64 source books, 64 products, 35 packages, level-scoped config | same; **no sale** | version/effective-date semantics unexplained inline | book sale GOVERNANCE_REQUIRED | inline explanation | sale capability | P2 | V1 (config) / V2 (sale) |
| 12 | **Student 360** | 704-line monolithic page, 8-fetch fan-out, contract link column | tabbed, deep-linkable, lazy tabs, **Finance tab** | monolithic; UUID fallbacks in the attendance block; no books section | — | tabs + lazy + Finance tab | — | P1/P2 | V1 (as-is) |

---

# O. ACADEMIC / BOOKS MODEL

**The healthiest area of the product** — ratified, implemented, and verified end to end.

```
Subject → Program (publisher shown) → Curriculum → Level (42 active)
        → Book Package (35) → Book Products (64) ← built from 64 publisher source books
```

| Fact | Class | Note |
|---|---|---|
| ADR-044 Phase 2 shipped: `books.py` router, package-first catalog UI | **A + B** | governance docs still say "NOT IMPLEMENTED" → CR-8 |
| **Grammar Friends is a GRAMMAR_BOOK inside Family & Friends** — never a program, curriculum, level, or nav item | **A + B** | reclassification act holds; verified |
| F&F Starter = Class + Workbook (no grammar); L1–L12 via odd/even unit-range partner resolution | **B** | |
| Beehive Starter + L1–12; French Édito (A1–C1), Les Loustics (L1–6), Imagine (L1–4) | **B** | publishers OUP / Didier / Hachette FLE on program cards |
| Human labels everywhere (Class Book / Workbook / Grammar Book) — never `MAIN_COURSE_BOOK` or `book_source_books` | **B** | |
| **Book sale / price / purchase history** | **F** | GOVERNANCE_REQUIRED — new capability family (Master Scenarios E2). **Not V1** |
| Level → required package never reaches registration | **B gap** | data exists; UX_ONLY join; P2 |
| Package pricing permitted by ADR-044 Q7 | **A (decided, not implemented)** | feeds CR-3 |

**V1 verdict: IN as configuration and catalog. OUT as commerce.** A staff member can answer "which physical books does F&F Level 2 need?" in ≤3 clicks. They cannot sell one, and must not be able to before governance.

---

# P. V1 LAUNCH SCOPE

**EduNova V1 (5 September 2026) = the reception-and-operations spine, permission-gated, human-labeled, tenant-isolated.**

| # | In scope | Condition |
|---|---|---|
| 1 | Student identity — Latin required, Arabic optional (RTL inputs only) | ships as-is |
| 2 | Registration wizard `/intake/new` | **after the CR-13 ruling + resume affordance** |
| 3 | Admission requests (create/cancel/enroll/notes) | ships as-is; + forward link if cheap |
| 4 | Enrollment 11-state lifecycle + group assign/transfer | ships as-is |
| 5 | Groups CRUD + lifecycle | ships as-is (no teacher/price/schedule config) |
| 6 | Weekly Schedule + group timetable (**interim, client-derived**) | ships as-is; disclose the 100-lesson bound |
| 7 | Attendance **workspace only** | **after the legacy route is retired** |
| 8 | Assessments lifecycle + results | ships; UUID-fallback cleanup is P1 |
| 9 | Academic Catalog + Books configuration (package-first) | ships as-is |
| 10 | Finance AR: Student Accounts → contract → invoice → payment → refund → receipt | ships as-is; **with realistic data** |
| 11 | Documents / templates / certificates / receipts (ADR-045) | ships as-is |
| 12 | Identity + RBAC administration | ships; **+ canonical roles if GD-5 is ruled** |
| 13 | Reception cockpit + Dashboard pulse + 8-zone nav | ships as-is |

**Acceptance gate (4 Sept, from Blueprint §28) — unchanged and still the right test:** a receptionist with one walkthrough creates a student (Arabic optional) → enrolls to a group/package → creates a contract → records a payment → verifies the remaining balance, from Student 360, in under 4 minutes. A teacher opens Schedule → finds today's class → opens the lesson → reaches attendance *(note: recording attendance is a Reception action per D-12 — the gate's wording predates that clarification and should be read as "opens the attendance surface")*. A coordinator opens Catalog → finds a program's packages → verifies books per level. All gated by existing permissions, no 403 surprises, honest empties, no raw UUID as a primary label, no `window.prompt`.

**The gate cannot be honestly executed on 1 contract / 1 payment / 3 sessions / 9 lessons.** Seeding realistic demo data is P0, not polish.

---

# Q. EXPLICIT V1 EXCLUSIONS

Each excluded for a stated reason — none merely "not done yet".

| Excluded | Reason | Class |
|---|---|---|
| **Payroll / teacher compensation** | future HR/Personnel BC; explicitly not authorized | **A (forbidden)** |
| **Cash desk / cash session / cashbox / treasury** | rejected island; reopen only on fresh evidence | **A (forbidden)** |
| **Expenses / money-out** | never designed anywhere; would be a new BC | **F (greenfield)** |
| **Family accounts / family billing** | no party model; no source truth; field evidence contradicts | **F + architectural** |
| **Sibling / family discount** | rule content does not exist | **F** |
| **Any discount policy engine** | parameters `POLICY_UNDEFINED` | **F** |
| **Monthly recurring billing, outstanding, aging, delinquency, installments, dunning** | all depend on CR-1 | **G (blocked)** |
| **Group pricing engine / PriceSnapshot** | CR-2 + CR-3 unresolved | **G (blocked)** |
| **Book sale / purchase history / stock** | new capability family | **F** |
| **Scheduling BC** (recurrence, rooms, holidays, cancellations, make-up, conflicts) | designed, never authorized | **E** |
| **Prospect / placement / level-decision pipeline** | designed, scope OPEN | **E** |
| **Attendance corrections** | rejected vocabulary | **A (forbidden)** |
| **Assessment types / triggers** | frozen by ADR-034 | **A (forbidden)** |
| **Analytics / reporting engine / notifications** | not modules; ADR-045 provides report *definitions* only | **A** |
| **MAS import automation** | gates not re-verified | **E** |
| **Parent / student portals** | P2 | **D** |
| **Full RTL shell flip** | P1, deliberately deferred (R-05) | **A (deferred)** |
| **Universal Person** | rejected at BCMP-006 | **D** |
| **Any new permission vocabulary** | requires governance | **A** |

**This list is a boundary to communicate, not a backlog to clear.** A school expecting to run its cash drawer, expenses, teacher pay, price list, or a family account through EduNova on 5 September **cannot** — and must be told before launch day.

---

# R. P0 DEFECTS

Block normal school operation or the 4-Sept gate.

| ID | Defect | Type | Action | Authorization |
|---|---|---|---|---|
| **P0-1** | Legacy `/attendance` + `/attendance/sessions/new` still routed; UUID slices used as **primary labels** for sessions/enrollments/students — wrong-student data-entry risk | UX_ONLY | redirect `/attendance` → `/attendance/workspace`; quarantine the screen | none needed |
| **P0-2** | Demo data far too thin (1 contract / 1 invoice / 1 payment / 0 refunds) — the gate cannot be honestly executed and the refund path has never run | DATA/SEED | deliberate seeding act on the demo tenant | **needs authorization (DB writes)** |
| **P0-3** | Registration wizard partial failure leaves a half-registered student with no resume path | UX_ONLY | name what was created and what wasn't; one link resuming at the failing step | none needed |
| **P0-4** | **CR-13 ruling** on the wizard payment step | GOVERNANCE | ratify or revert — it cannot ship undecided | **owner** |
| **P0-5** | 249 dirty files, nothing committed on `feat/frontend-ux-01` — one accidental reset destroys five UX acts | PROCESS | commit / PR the branch | **owner** |
| **P0-6** | No teacher visible on any group (assignment API unexposed) — reception cannot answer "who teaches this group?" | API+FE (domain done) | smallest exposure slice: `GET/POST group-teacher-assignments` + Group "Teacher" + TeacherDetail "Groups" | **needs authorization** |

*P0-6 is P0 for operational coherence and P1 for the gate — the owner may defer it to the week after launch without failing the gate.*

---

# S. P1 DEFECTS

| # | Defect | Type |
|---|---|---|
| S-1 | `TeacherDetail` exposes **salary** to any `teachers.view` holder — teachers see colleagues' salaries | GOVERNANCE + UX |
| S-2 | Teacher has no "my lessons" scoping — sees the whole school's schedule (`?teacher_id=` exists) | UX_ONLY |
| S-3 | Assessment grading/list show **student/program/level UUID fallbacks** without view permission | UX_ONLY |
| S-4 | No canonical Receptionist / Cashier / Coordinator roles | SEED + GOVERNANCE |
| S-5 | Discount has no reason and no authorizing actor (BR-FIN-032 unmet) | BACKEND + GOVERNANCE |
| S-6 | Student-account roll-up is a client join over all contracts (R-03) | BACKEND |
| S-7 | Schedule client week-scan caps at 100 lessons; no server `?from=&to=` (R-01) | BACKEND |
| S-8 | Attendance roster derived from an unbounded enrollment fetch (R-02) | BACKEND |
| S-9 | Backend ignores `search=` on legacy Students/Groups lists — the UI implies server search | UX_ONLY |
| S-10 | Dashboard counts and the outstanding-DZD total come from a bounded fetch — can under-report | UX_ONLY |
| S-11 | Admission → enrollment traceability link missing | UX_ONLY |
| S-12 | Academic Catalog loses state on refresh (in-memory, no deep links) | UX_ONLY |
| S-13 | Documentation synchronization act for CR-8 (stale governance misdirects every future act) | DOCS |
| S-14 | Finance **tab** in Student 360 (Blueprint §14 asked for a tab; a link column shipped) | UX_ONLY |
| S-15 | Surface "enrollment with no contract" as a findable exception | UX_ONLY |
| S-16 | Enrollment Promote uses prompt-grade input; the promotion policy itself stays OPEN | UX_ONLY + OPEN |

---

# T. P2 / FUTURE

**P2 (after V1, no governance needed):** Student 360 tabs + lazy loading · books/package section in 360 · progress timeline or relabel "Student Progress" · assessments in group context · enrollment history timeline · catalog route-driven state + Package→Units→Lessons depth · level→required-package at registration review · canned one-click reports over existing ADR-045 sources · remove the unreachable `OVERPAID` branch · inline explanation of version/effective-date semantics · nav icon polish · empty states with permission-gated CTAs.

**FUTURE (governance first, in dependency order):** pricing source (GD-3/GD-4) → billing cadence implementation (GD-1) → outstanding/aging/delinquency → party/payer model (GD-2) → family billing and sibling discount → scheduling BC → prospect/placement pipeline → level completion + promotion policy → book sale → cash handling (evidence-gated) → expenses (new BC) → HR/Personnel BC and payroll → portals → analytics/notifications.

---

# U. GOVERNANCE DECISIONS REQUIRED

| ID | Decision | Options | Blocks | Urgency |
|---|---|---|---|---|
| **GD-1** | **Billing cadence** — is EduNova a monthly biller or a per-contract biller? | (a) ratify one-shot-per-contract as the product model and formally retire BR-FIN-001/003/006/013–015 · (b) ratify monthly and schedule the implementation as a new ADR | Outstanding, aging, overdue, reminders, delinquency, pro-ration, installments, invoice line items, Study-Contract auto-creation | **HIGHEST — before any Finance rule work** |
| **GD-2** | **Party / payer model** — does a guardian or payer exist as an entity? | (a) keep the two columns permanently · (b) authorize a Discovery for a party model | Family accounts, sibling billing, cross-invoice payment, payer on receipt, "who actually owes" | HIGH (not launch-blocking) |
| **GD-3** | **Pricing ownership implementation** — a rule ratified 4× and never built | (a) build the Group price field + `GroupPriceSet` · (b) formally record that pricing stays manual in V1 | PriceSnapshot, invoice line items, any pricing UX | HIGH |
| **GD-4** | **Which artifact carries the price** — Group vs Book Product/Package (CR-3) | (a) Group only · (b) Group + package pricing per ADR-044 Q7 with an explicit precedence rule | Same as GD-3 | HIGH (paired with GD-3) |
| **GD-5** | **Canonical roles** — seed Receptionist / Cashier / Coordinator? | (a) seed all three with a ratified code set · (b) leave role-building to each school | Staff onboarding; persona-appropriate landing | **MEDIUM-HIGH — wanted before real staff onboard** |
| **GD-6** | **Salary visibility** — who may see `teachers.salary`? | (a) split into a new permission code (needs vocabulary approval) · (b) remove salary from the general detail view · (c) accept the exposure | A live data-exposure defect | **MEDIUM-HIGH** |
| **GD-7** | **Discount audit fields** (CR-7) — restore reason + authorizing actor? | (a) additive columns + UI · (b) formally withdraw BR-FIN-032 | Discount policy work; audit completeness | MEDIUM |
| **GD-8** | **Registration payment step** (CR-13) | (a) **ratify** — amend Blueprint §10, accept a money-write inside a non-transactional wizard, make P0-3 mandatory · (b) **revert** — step 4 creates the contract only and hands off to Finance | The wizard's shape at launch; the gate script | **P0 — before 4 Sept** |
| **GD-9** | **BR-FIN-029 / cash rule status** (CR-4) | (a) formally withdraw it with the island · (b) reinstate it and re-open cash handling on fresh evidence | Documentation integrity; any future cash work | MEDIUM (doc hygiene with real meaning) |
| **GD-10** | **Teacher-assignment API exposure** (P0-6) | (a) authorize the smallest slice now · (b) defer past launch | "Who teaches this group?"; coordinator staffing; the teacher's groups | **MEDIUM-HIGH — launch coherence** |
| **GD-11** | **Demo-data seeding act** (P0-2) | authorize deliberate writes to the demo tenant | The 4-Sept gate itself | **P0** |
| **GD-12** | **Sibling discount** (E-1) — is it a real business rule? | (a) specify it (rule, base, cap, stacking, approval) · (b) declare it out of product | Family billing | LOW until GD-2 |
| **GD-13** | **Documentation synchronization** (CR-8) | authorize a docs-only act appending dated post-act sections to the two stale governance documents | Every future implementer's accuracy | MEDIUM |

---

# V. FINAL PRODUCT CONTRACT

**What EduNova IS on 5 September 2026.**

A **reception-and-operations school ERP** for a language academy, covering: student identity (Latin required, Arabic optional with RTL inputs); a guided registration wizard; admission requests; an 11-state enrollment lifecycle with group assignment and transfer; group lifecycle management; lesson operations; a weekly schedule view; roster-based attendance (recorded by Reception, view-only for Teachers); the assessment lifecycle; a package-first academic catalog (English Family & Friends and Beehive, French Édito / Les Loustics / Imagine, with Grammar Friends correctly composed as a Grammar Book inside Family & Friends); accounts-receivable finance in Algerian Dinar (student accounts → contracts → invoices → payments → recording-only refunds → receipts); a document, template, and certificate engine; and runtime role-based access control — all permission-gated, human-labeled, and tenant-isolated.

**What EduNova is NOT on 5 September 2026.**

It is **not** a cash office (no drawer, no session, no reconciliation). It is **not** an expense or treasury system (never designed). It is **not** a payroll system (future HR BC, not authorized). It is **not** a pricing engine (amounts are typed by hand; the school's price list lives outside the product). It is **not** a family-billing system (no guardian identity, no family account, no shared payment). It is **not** a scheduling engine (no recurrence, rooms, holidays, conflicts, or make-up lessons). It is **not** a book store (catalog only, no sale). It is **not** an analytics or notification platform. And it does **not** decide placements or promotions — those remain human judgments the system records rather than governs.

**The one honest caveat that belongs in the contract:** the AR chain has been exercised exactly once in the database. Launch confidence rests on the seeding act (P0-2) and the 4-Sept gate, not on production history.

---

# W. IMPLEMENTATION DEPENDENCY GRAPH

```
GOVERNANCE LAYER (nothing below the line moves without these)
  GD-8  wizard payment step ────────────┐
  GD-11 seed authorization ─────────────┤
  GD-1  billing cadence ────────────────┼─────────────┐
  GD-3+GD-4 pricing ownership/carrier ──┤             │
  GD-2  party/payer model ──────────────┤             │
  GD-5  canonical roles ────────────────┤             │
  GD-6  salary visibility ──────────────┤             │
  GD-10 teacher-assignment exposure ────┘             │
                                                      │
LAUNCH-CRITICAL (no new backend, no migrations)       │
  P0-1 retire legacy /attendance ──▶ safe attendance  │
  P0-3 wizard resume affordance ───▶ safe registration│ (mandatory if GD-8 = ratify)
  P0-5 commit/PR the branch ───────▶ protects all     │
  P0-2 seed demo data (GD-11) ─────▶ 4-Sept gate      │
        │                                             │
        └──▶ GATE DRY RUN ──▶ LAUNCH 5 Sept           │
                                                      │
POST-LAUNCH, UNBLOCKED (no governance)                │
  S-2 teacher "my lessons"       S-3 UUID placeholders│
  S-9 search honesty             S-10 bounded counts  │
  S-11 admission→enrollment      S-14 Finance tab     │
  S-15 contract-less enrollment  S-12 catalog routes  │
                                                      │
POST-LAUNCH, SMALL AUTHORIZATION                      │
  GD-10 ──▶ teacher on group ──▶ coordinator staffing │
  GD-5  ──▶ canonical roles ───▶ persona landing      │
  GD-6  ──▶ salary rule                               │
  S-6/S-7/S-8 server filters + finance aggregation    │
  GD-13 ──▶ documentation synchronization             │
                                                      │
BLOCKED CHAIN (strictly ordered, all downstream of governance)
  GD-3+GD-4 ──▶ price source ──▶ PriceSnapshot ──▶ invoice line items
  GD-1 ─────────────────────────▶ billing cadence impl ──▶ outstanding/aging ──▶ delinquency
  GD-2 ──▶ party model ──▶ payer on payment ──▶ family grouping
                                   └──▶ GD-12 sibling discount ──▶ allocation
  evidence ──▶ Discovery ──▶ ADR ──▶ cash handling
  new BC ───────────────────────────▶ expenses
  new BC ───────────────────────────▶ HR/Personnel ──▶ payroll
```

**Reading the graph:** everything in the launch-critical band needs zero backend and zero migrations. Everything in the blocked chain needs a decision *before* an estimate, not after.

---

# X. RECOMMENDED EXECUTION ORDER

| # | Step | Type | Authorization | Risk |
|---|---|---|---|---|
| **X0** | **Owner review of this baseline** — rule GD-8 and GD-11 at minimum | GOVERNANCE | owner | none |
| **X1** | Commit / PR `feat/frontend-ux-01` (P0-5) | PROCESS | owner | none — protects everything below |
| **X2** | Retire legacy `/attendance` → redirect to the workspace (P0-1) | FRONTEND | none | trivial |
| **X3** | Wizard resume affordance (P0-3) — mandatory if GD-8 ratifies the payment step | FRONTEND | none | low |
| **X4** | Apply the GD-8 ruling to the wizard (keep + document, or remove the payment field) | FRONTEND | GD-8 | low |
| **X5** | Seed a realistic demo tenant (P0-2) | DATA/SEED | GD-11 | writes to the demo DB only |
| **X6** | **4-Sept acceptance-gate dry run** in the browser (Blueprint §28) | VERIFY-ONLY | none | none |
| **X7** | **LAUNCH 5 Sept** | — | owner | — |
| X8 | Teacher "my lessons" default + assessment UUID placeholders + search honesty + bounded counts (S-2/S-3/S-9/S-10) | FRONTEND | none | low |
| X9 | Salary visibility fix (GD-6) + canonical roles seed (GD-5) | UX + SEED | GD-5, GD-6 | low |
| X10 | Teacher-assignment API exposure + Group/Teacher UI (GD-10, P0-6) | BACKEND(API)+FE | GD-10 | small — tables exist, no migration |
| X11 | Server filters (lessons `from/to`, enrollments `group_id`) + finance aggregation (S-6/S-7/S-8) | BACKEND(API) | none expected | medium |
| X12 | Documentation synchronization act (GD-13, CR-8) | DOCS-ONLY | GD-13 | none |
| X13 | P2 UX queue (360 tabs, catalog routes, books-in-360, progress, group assessments) | FRONTEND | none | low |
| X14 | **Governance queue in order:** GD-1 cadence → GD-3/GD-4 pricing → GD-7 discount audit → GD-2 party model → scheduling BC → level completion | BOARD | Board | — |

**Constraints for every slice:** tests required and never weakened; the Alembic head stays `d4e5f6a7b8c9` unless a slice explicitly authorizes a migration (none expected in X0–X13); zero DB writes except X5.

---

# WHAT WE KNOW

1. The certified spine is real: students, registration, enrollment, groups, lessons, schedule (interim), attendance, assessments, AR finance, documents, RBAC — permission-gated, tenant-isolated, human-labeled.
2. Finance is **accounts receivable only**, by ratified decision, and the obligation belongs to the **enrollment**.
3. The **guardian is two text columns**; the entity form was explicitly rejected; **no family model has ever existed** in either repository.
4. **Payroll and cash handling are out** — one unauthorized, one rejected; both need a new bounded context or fresh evidence.
5. The **academic/books model is the strongest area** — ADR-044 Phase 2 shipped, hierarchy verified, Grammar Friends correctly composed, no book sale.
6. The **binding UX contract specifies a 4-step wizard that does not collect payment**; the shipped wizard has 5 steps and collects payment.
7. **Governance documentation is stale on 5 load-bearing points** (permission counts, books, wizard, schedule, student accounts).
8. The **whole Finance model has been exercised once**; refunds never at all.
9. Three roles exist; the **primary Finance actor has no role**.
10. Roughly **a quarter of the 38 documented `BR-FIN-*` rules** survive in enforced form.

# WHAT WE DO NOT KNOW

1. Whether EduNova is meant to bill monthly or per contract — **no document records the change** (CR-1).
2. Where the price comes from, and which artifact carries it (CR-2, CR-3).
3. Any discount rule at all — sibling, family, early-payment, scholarship, promotion: all names without content.
4. Whether a guardian, family, or payer is meant to exist as an entity.
5. Whether legal guardianship and financial responsibility are the same thing — **never distinguished anywhere**.
6. Any teacher-compensation rule: hourly vs monthly, payable hours, cancellations, replacements, historical preservation.
7. Whether the school actually runs cashier shifts (no current evidence either way).
8. Whether promotion has any policy, and what level completion means.
9. Which codes a canonical Cashier / Receptionist / Coordinator should hold.
10. Whether the product behaves correctly at operational volume — nothing has been tested past a single transaction.

# WHAT MUST BE DECIDED

**Before launch:** GD-8 (wizard payment step) · GD-11 (seed authorization).
**Strongly recommended before launch:** GD-5 (canonical roles) · GD-6 (salary visibility) · GD-10 (teacher on group).
**Before any Finance rule work:** GD-1 (cadence) · GD-3 + GD-4 (pricing) · GD-7 (discount audit).
**Before any family capability:** GD-2 (party model) · GD-12 (sibling discount).
**Documentation integrity:** GD-9 (BR-FIN-029) · GD-13 (doc sync).

# WHAT CAN BE IMPLEMENTED NOW

Zero governance, zero backend, zero migrations: retire the legacy attendance route · wizard resume affordance · teacher "my lessons" default filter · assessment UUID → honest permission placeholders · remove or label misleading `search` inputs · bound or label Dashboard counts · admission → enrollment link · Finance tab in Student 360 · surface contract-less enrollments · catalog route-driven state · Student 360 tabs and lazy loading · remove the unreachable `OVERPAID` branch · commit the branch.

# WHAT MUST NOT BE IMPLEMENTED YET

Monthly billing, outstanding/aging/delinquency, installments or dunning · any pricing engine, price field, or PriceSnapshot · any discount type, policy, threshold, or sibling/family discount · family accounts, payer entities, cross-invoice allocation · cash desk, cash sessions, cashbox, treasury, expenses · payroll or teacher compensation of any kind · book sale, purchase history, stock · the scheduling BC (recurrence, rooms, holidays, conflicts, make-up) · prospect/placement pipeline · attendance corrections · assessment types/triggers · analytics, reporting engines, notifications · parent/student portals · MAS import automation · full RTL shell flip · **any new permission vocabulary**.

---

# EDUNOVA V3 PRODUCT BASELINE

## 🟢 GREEN — ratified and safe to implement

| Item | Why green |
|---|---|
| Student identity (Latin + optional Arabic, RTL inputs) | ADR-037 + Blueprint §21 |
| Admission requests (create/cancel/enroll/notes) | ADR-033 |
| Enrollment 11-state lifecycle + group assign/transfer | ADR-029 |
| Groups CRUD + lifecycle | ADR-030 |
| Lessons lifecycle | ADR-042 |
| Weekly Schedule + group timetable (interim, disclosed) | Blueprint §12 |
| Attendance **workspace** (Reception records, Teacher view-only) | ADR-032 + D-12 |
| Assessments lifecycle + results | ADR-034 |
| Academic Catalog + Books **configuration**, package-first | ADR-044 Phase 2 |
| Finance AR chain: contract → invoice → payment → refund → receipt | ADR-035 + ADR-040 + ADR-045 |
| Documents / templates / certificates | ADR-045 |
| Identity + RBAC administration, permission-gated nav | ADR-026/027 + Blueprint §31 |
| **Retire the legacy `/attendance` route** | Blueprint §13 |
| **Wizard resume affordance** | honest-failure principle |
| **Teacher "my lessons" default filter** | endpoint exists; governance J11 |
| **UUID → honest permission placeholders** | Blueprint §31 no-raw-UUID rule |
| **Student 360 tabs, Finance tab, catalog routes** | Blueprint §9 / §14 / §15 |
| **Seed realistic demo data** | required by the ratified 4-Sept gate (authorize the act) |

## 🟡 YELLOW — requires clarification or a bounded decision

| Item | The bounded question |
|---|---|
| **Registration wizard payment step (CR-13 / GD-8)** | ratify or revert — **P0, before 4 Sept** |
| Canonical Receptionist / Cashier / Coordinator roles (GD-5) | seed them, and with which codes? |
| Salary visibility (GD-6) | permission split, removal, or accept? |
| Teacher-assignment API exposure (GD-10) | authorize the smallest slice now or defer? |
| Discount reason + authorizing actor (GD-7) | restore the fields or withdraw BR-FIN-032? |
| BR-FIN-029 cash rule (GD-9) | withdraw formally or reinstate? |
| Documentation synchronization (GD-13) | authorize the docs-only append act |
| Server-side filters + finance aggregation | small API acts; confirm no contract change |
| Admission → enrollment traceability link | trivial UX; confirm it implies no pipeline |
| Promotion UX (drawer + level picker) | safe to build; the **policy** behind it stays OPEN |
| Level → required package at registration review | client join over existing data; confirm it implies no book sale |

## 🔴 RED — must not be implemented before a governance decision

| Item | Blocking decision |
|---|---|
| Monthly recurring billing / billing periods / pro-ration | **GD-1** |
| Outstanding · aging · overdue · reminders · delinquency | **GD-1** |
| Installments · payment plans · dunning · late fees | **GD-1** |
| Invoice line items / fee types | **GD-1** |
| Study-Contract auto-creation on enrollment activation | **GD-1** |
| Group price field · `GroupPriceSet` · any pricing engine | **GD-3 + GD-4** |
| PriceSnapshot | GD-3 + GD-4 (then BD-026) |
| Any discount type, policy, or threshold engine | **GD-7 + E-4** |
| Sibling / family discount | **GD-12** (and GD-2 first) |
| Family accounts · guardian entity · payer entity | **GD-2** |
| Cross-invoice payment allocation · one payment for many children | **GD-2** + reopens rejected vocabulary |
| Credits · credit transfers | new ADR (rejected vocabulary) |
| Cash desk · cash session · cashbox · treasury | **evidence → Discovery → ADR** |
| Expenses · money-out | **new bounded context** |
| Payroll · teacher compensation · `payroll.*` permissions | **HR/Personnel BC, Board authorization** |
| Book sale · purchase history · stock | new capability family |
| Scheduling BC (recurrence, rooms, holidays, conflicts, make-up) | Board scope |
| Prospect / placement / level-decision pipeline | scope OPEN |
| Attendance corrections | rejected vocabulary |
| Assessment types / triggers | ADR-034 freeze |
| Analytics · reporting engine · notification engine | not modules |
| Parent / student portals · Universal Person | deferred / rejected |
| MAS import automation | gates unverified |
| **Any new permission code** | governance |

---

```
PRODUCT TRUTH RECONCILIATION: COMPLETE
MODE: READ-ONLY

SOURCE CHANGES:      0
BACKEND CHANGES:     0
FRONTEND CHANGES:    0
DATABASE CHANGES:    0   (read-only SELECT probes only)
MIGRATION CHANGES:   0   (alembic head unchanged: d4e5f6a7b8c9)
SEED CHANGES:        0
TEST CHANGES:        0
PERMISSIONS CREATED: 0
STAGED:              NONE
COMMIT:              NONE

CONTRADICTIONS RESOLVED BY THIS AUDIT: 0  (14 live conflicts registered; 4 recorded as previously resolved)
BUSINESS RULES INVENTED:               0
IMPLEMENTATION:                        NOT AUTHORIZED
NEXT STEP:                             OWNER REVIEW — rule GD-8 and GD-11 first
STOP
```
