# EDUNOVA — V3 MASTER IMPLEMENTATION PLAN

| | |
|---|---|
| **Mode** | READ-ONLY / PLANNING ONLY — **no code, no database, no migration, no seed, no test, no UI change was made by this act** |
| **Date** | 2026-08-22 |
| **Source of truth** | `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` — canonical, as amended by the Owner Decision Reconciliation (§29, §30) |
| **Repository** | `C:\Users\abdos\OneDrive\Desktop\EduNova\edunova-erp` |
| **Git** | branch `feat/frontend-ux-01` @ `b506d9d` — pre-existing WIP in the tree, nothing staged |
| **Alembic** | head `d4e5f6a7b8c9`, `current` == head |
| **Output** | THIS FILE ONLY |

---

## HOW TO READ THIS PLAN

This document does not decide anything. It converts the canonical Product Truth into an ordered sequence of small acts, and states for each one whether it may start today or is waiting on a named ruling.

**Three act classes, and the distinction is load-bearing:**

| Class | Prefix | Produces | May start today? |
|---|---|---|---|
| **Governance act** | `GOV-` | A document — an ADR, an amendment, a ratification, a discovery pack | Yes, but it writes no code |
| **Implementation act — READY** | `ACT-` | Code, tests, and where stated an additive migration | **Yes** |
| **Implementation act — BLOCKED** | `ACT-` | The same, later | **No** — a named `GOV-` act must land first |

**The rule this plan is built on.** Product Truth V3 §29 defines `OWNER_DECIDED` as *product intent settled, implementation still blocked*. An owner ruling on what the product is, is not an authorization to build it. Every Admission act below is owner-decided product truth **and** blocked, because ADR-033 still binds the codebase and forbids the exact table and command names those acts need. This plan never treats a ruling as a permit.

**What this plan may not do, and does not do:**

- It invents no business rule. Where Product Truth says a rule has no content, the act says `NOT_DECIDED` and stops.
- It resolves no `CONFLICT` and no `NOT_DECIDED` item. It records which act is blocked by which one.
- It plans no work on anything marked `CONFLICT`, `NOT_DECIDED` or `OUT_OF_SCOPE` — such work appears only as a blocked act whose first dependency is the governance ruling.
- It does not narrow, simplify, or reinterpret any owner decision.

**Preserved verbatim from the canonical baseline, and binding on every act below:**

Admission is the original demand-management workflow, not a CRUD screen · preliminary registration is free and takes no payment · contact attempts are business history and follow-up dates are first-class workflow data · the system recommends and management decides · placement testing is a real requirement gating approval where a Program requires it · Guardian → 1..N Students, Student → 1..N Guardians, siblings derived and never a first-class entity · Enrollment is a separate bounded context that Admission requests and never persists · the system NEVER creates a group automatically · Finance is Accounts Receivable only · Financial Operations (cash, change, expenses, payroll, treasury) is a separate unresolved discovery and may not be grafted onto AR · billing cadence unresolved · pricing ownership and carrier unresolved · family billing unresolved · sibling discount unresolved · Operations Center unresolved.

### Optimization order

Acts are sequenced by **correctness → domain boundaries → data integrity → workflow integrity → UX → polish**, not by feature count. Where a lower-priority act is cheap and shares no files with a higher-priority one, the plan says so rather than inflating the critical path.

### Scope legend

| Symbol | Context budget for the implementing session |
|---|---|
| **XS** | < 15k tokens — one or two files, one test |
| **S** | 15–40k — a few files in one layer |
| **M** | 40–90k — a full backend slice or a substantial screen |
| **L** | 90–180k — a full vertical slice across backend, migration, API and UI |
| **XL** | > 180k — should be split before starting |

### Act field schema

Every act below carries the same sixteen fields, in this order: **1** Act ID · **2** Domain · **3** Objective · **4** Product Truth sections used · **5** Owner decisions required · **6** ADR/governance dependency · **7** Backend changes · **8** Frontend changes · **9** Database/migration changes · **10** Permissions required · **11** Tests required · **12** Acceptance criteria · **13** Dependencies on previous acts · **14** Explicit non-goals · **15** Risk if implemented incorrectly · **16** Expected token/context scope.

---

## PHASE MAP

| Phase | Theme | Acts | Status |
|---|---|---|---|
| **0** | Governance — unblock everything else | GOV-01…GOV-12 | Ready (documents only) |
| **1** | Correctness — stop the live defects | ACT-01…ACT-03 | **READY** |
| **2** | Domain boundary and data integrity — the Admission record | ACT-04…ACT-06 | **READY** |
| **3** | Workflow integrity — honest partial failure, role-correct defaults | ACT-07, ACT-08 | **READY** |
| **4** | Server-side correctness — move joins and scans off the client | ACT-09…ACT-12 | READY (ACT-11 needs an engineering authorization) |
| **5** | UX and polish on already-decided contracts | ACT-13…ACT-16 | READY (ACT-15, ACT-16 need their own small authorizations) |
| **6** | Admission demand-management restoration | ACT-17…ACT-22 | READY — GOV-01 ratified (ACT-20 still needs a demand threshold) |
| **7** | Placement testing | ACT-23…ACT-25 | READY — GOV-03 ratified 2026-08-24 as ADR-033 §20 (Amendment A2) |
| **8** | Party model — Guardian → 1..N Students | ACT-26, ACT-27 | READY — GOV-02 ratified 2026-08-24 as ADR-037 §18 (Amendment A1) |
| **9** | Coordinator staffing — teacher assignment | ACT-28 | READY — GOV-11 ratified |
| **10** | Finance beyond the certified chain | ACT-29…ACT-31 | **BLOCKED — GOV-04 / GOV-05 / GOV-10** |
| **11** | Financial Operations and Operations Center | — | **BLOCKED — GOV-06 / GOV-07; not scopeable yet** |

---

## PHASE 0 — GOVERNANCE ACTS

These produce documents. None of them writes code. They are listed first because eleven of the twelve implementation phases below wait on one of them, and because the largest owner-decided area of the product — Admission — cannot move at all until GOV-01 lands.

**A note on sequencing.** GOV-01 is first because it unblocks six implementation acts and is the only governance act whose ruling is already made — the owner chose option (a) in Product Truth §29 OD-1, so this act *records* a decision rather than taking one. Everything after GOV-01 requires an actual decision and can be sequenced to the owner's availability.

---

### GOV-01 — ADR-033 Amendment: restore the Admission demand-management model

**1. Act ID** GOV-01
**2. Domain** Admission / governance
**3. Objective** Amend ADR-033 so the codebase constraint matches the owner-decided product truth. Correct the R-6 rationale, restore the §7 lifecycle, withdraw the §11 refusal of `admission_contact_attempts`, and unfreeze the §13 vocabulary for the contact, decision and recommendation terms.
**4. Product Truth sections used** §3.2, §3.3, §3.4, §5, §26 (Admission rows), §27 Tier 1, §29 OD-1, §30 items 1/3/6
**5. Owner decisions required** **None — already ruled.** §29 OD-1 chose option (a). This act records the ruling in the ADR chain; it must not re-open it.
**6. ADR/governance dependency** Amends ADR-033 (APPROVED 2026-08-03). Must state that R-6's premise — that the pipeline was agent-invented — is contradicted by T1 190,349 / 190,351, and that the amendment rests on the owner's ruling, not on a re-reading of the ADR.
**7. Backend changes** None
**8. Frontend changes** None
**9. Database/migration changes** None
**10. Permissions required** None. The amendment must state explicitly whether any *new* permission vocabulary is authorized for pipeline transitions, because R-8 currently makes new vocabulary OUT_OF_SCOPE. If it is silent, ACT-17 through ACT-22 remain blocked on that point alone.
**11. Tests required** None
**12. Acceptance criteria** The amendment names each superseded clause (R-6, §7, §11, §13) and its replacement; it states the state set that is authorized for implementation, because §29 OD-1 records that the owner named workflow *stages*, not a normative enumeration of state codes; it states whether new permission codes may be created; `ADR_INDEX.md` and the Product Truth §29 supersession register are updated in the same act; no historical text is deleted.
**13. Dependencies on previous acts** None
**14. Explicit non-goals** Does not specify the demand threshold (NOT_DECIDED, §8.2 G-2); does not decide placement ownership (GOV-03); does not decide the party model (GOV-02); does not classify the registration wizard step-4 payment (GOV-09); does not authorize the Operations Center (GOV-07); writes no code.
**15. Risk if implemented incorrectly** If the amendment does not enumerate the authorized state set, every act in Phase 6 will have to invent it — exactly the failure ADR-033 R-6 originally alleged. If it is silent on permission vocabulary, Phase 6 stalls a second time after work has started.
**16. Expected token/context scope** **S** — one ADR amendment plus two index updates.

---

### GOV-02 — GD-2: name the owning context for guardian identity — **RATIFIED 2026-08-24 as ADR-037 §18 (AMENDMENT A1)**

**Outcome.** Guardian identity is owned by the **Students BC** — option (b). A `guardian` entity with its own table and repository, plus a **`student_guardians` link table** carrying `relationship` ∈ {`FATHER`, `MOTHER`, `OTHER`} — **never a `parent_id` column**. The link is **optional in both directions**. Siblings are a **query over the link**, never a table. **ADR-037 R-9 is the one ADR amended** (narrowed, not lifted); **ADR-033 R-4 stands verbatim** and Admission gains only a nullable identity-only `guardian_id` FK. **Zero new permission codes.** **No payer field, no family invoice, no discount hook.** Full text: `docs/architecture/adr/ADR-037-students-domain-modernization.md` §18.

**1. Act ID** GOV-02
**2. Domain** Party model / governance — **ruled: the Students BC**
**3. Objective** Name the bounded context that owns guardian identity, so the owner-decided Guardian to 1..N Students relationship becomes buildable.
**4. Product Truth sections used** §4.1–§4.3, §16.2, §26 (Guardian rows), §27 Tier 2, §29 OD-3 and OD-8
**5. Owner decisions required** **None on the relationship — already ruled (OD-3).** The remaining question is architectural: option (a) a Guardian BC or table with a student link, or option (b) the Student BC owns a guardian entity. Option (c) — accept that guardian identity never exists — was withdrawn by OD-3 and may not be revived. — **RESOLVED: option (b), on four structural facts and not on preference (ADR-037 §18.3). ADR-033 §4's ownership matrix already named the Student BC as Guardian's owner and ADR-033 is FROZEN; the data already lives on `students`; option (a) could not satisfy field 6; and a new Guardian BC would need a BCMP discovery act over a surface the `information_schema` probe shows does not exist.**
**6. ADR/governance dependency** Amends ADR-033 R-4 if Admission is chosen, or ADR-037 R-9 if the Student BC is chosen. Exactly one of the two must be amended. — **SATISFIED: exactly one — ADR-037 R-9. ADR-033 received two dated clarifying notes recording that R-4 is *not* amended; its decision text is unchanged.**
**7. Backend changes** None
**8. Frontend changes** None
**9. Database/migration changes** None — **the act itself changed nothing; it *authorizes* two tables (`guardians`, `student_guardians`), one new PG enum (`guardianrelationship`, created not altered, so no `autocommit_block`) and one nullable FK, all additive, for ACT-26/ACT-27 to build. `alembic heads` still single (`f6a7b8c9d0e1`).**
**10. Permissions required** Must state whether guardian read/write needs its own permission codes or reuses `students.*`. — **STATED: it reuses `students.*`. `students.view` reads and searches, `students.create` registers, `students.update` edits, links and unlinks. **Zero new codes**; a `guardians.*` family is forbidden and `students.delete` stays REJECTED (R-1). ADR-037 §18.9.**
**11. Tests required** None
**12. Acceptance criteria** One owning context is named; the schema shape is mandated as a link table rather than a `parent_id` column, because a column cannot express either direction and was explicitly rejected in the primary source (§4.1); the ruling states in terms that no payer field, family invoice, or discount hook may ship with the party model (OD-8). — **ALL THREE MET: §18.2 names the Students BC; §18.6 mandates the link table and forbids a `parent_id`/`guardian_id`/`family_id` column on `students`; §18.7 states the OD-8 exclusion in terms and lists it column by column.**
**13. Dependencies on previous acts** None
**14. Explicit non-goals** Does not decide family billing (NOT_DECIDED); does not decide the sibling discount (GOV-10 / GD-12); does not decide the legal-guardian versus financial-payer distinction (E-14); does not create a parent portal (OUT_OF_SCOPE, R-9). — **ALL HELD, and §18.10 adds five more it declines: guardian deduplication/matching and merge, guardian deletion, whether a minor must have a guardian, a primary/emergency contact, the `guardians` backfill, and guardian registration from inside the admission flow.**
**15. Risk if implemented incorrectly** A ruling that allows a `parent_id` column makes Student to 1..N Guardians unrepresentable and silently contradicts OD-3. A ruling that bundles a payer field imports an undecided financial rule into a structural one. — **Both closed: the `parent_id` column is forbidden by name and the link table is ruled the only representable shape; §18.7 forbids every financial field, "not even behind a flag or a nullable column for later", and ACT-26 field 11's absence test is the enforcement.**
**16. Expected token/context scope** **S**

---

### GOV-03 — GD-A5: name the owning context for placement test, result and policy — **RATIFIED 2026-08-24 as ADR-033 §20 (AMENDMENT A2)**

**Outcome.** Program declares *whether* (one released column, `programs.requires_placement_test`); **Admission owns the test, the result, the recommended level, the override and the BR-005 gate**; **Assessment owns nothing** placement-related; **Enrollment is untouched**. No `Placement` bounded context. The CR-A5 tie between two T1 positions was broken **on structure, not tier** — `assessment_results.student_id` is NOT NULL while a placement candidate has no `students` row, there is no type discriminator (ADR-034 R-3 rejected `assessment_type`/`PLACEMENT`), `assessments.level_id` is NOT NULL and so inverts the causality, and the ratified catalog presumes an enrolled student in a group. Freezes **narrowed, not lifted**: ADR-034 §13 to the Assessment BC, ADR-031 §9 by one column, ADR-044 identically. **Zero new permission codes.** **A1 is untouched** — the gate is a guard on `Confirm`, so the §19.4 matrix gains no state and no edge. **Unblocks ACT-23, ACT-24, ACT-25.**

**1. Act ID** GOV-03
**2. Domain** Placement / governance
**3. Objective** Name the owning context for the placement test, the placement result, and the placement policy — separately if need be.
**4. Product Truth sections used** §6.1–§6.3, §26 (Placement rows), §27 Tier 2, §29 OD-2
**5. Owner decisions required** **None on existence — already ruled (OD-2).** Placement is a real requirement and may not be dropped. The open question is ownership among three primary-source-supported candidates: Admission (T1 138,402), Assessment (T1 152,367), Program policy (T1 135,299). **OD-2 states the ownership question is "explicitly left to architecture", making this a T3 act — performed 2026-08-24.**
**6. ADR/governance dependency** Touches ADR-033 if Admission owns it, and the ADR-034 assessment-type freeze if Assessment owns it — the freeze must be read explicitly, since a placement test is not one of the frozen types. **Delivered as ADR-033 §20; ADR-034 §13, ADR-031 §9 and ADR-044 §6 carry matching clarifying notes.**
**7. Backend changes** None
**8. Frontend changes** None
**9. Database/migration changes** None
**10. Permissions required** Must state which permission family gates placement. **Ruled: no new code.** `programs.update` for the flag, `admission.view` to read, `admission.create` to schedule and record, A1's existing `admission.decide` to override and to confirm.
**11. Tests required** None
**12. Acceptance criteria** Ownership is named for test, result and policy; the ADR-034 freeze interaction is addressed explicitly rather than assumed; the ruling restates the OD-2 invariants it must not break — management may override the recommendation, and placement never auto-mutates enrollment. **All met — §20.1 (the five invariants restated), §20.2 (the ruling), §20.3 (the ADR-034 reading), §20.8 (the freeze narrowings).**
**13. Dependencies on previous acts** None
**14. Explicit non-goals** Does not specify placement re-evaluation, which OD-2 permits only if a detailed policy is written later; does not decide the 500 DA placement fee (CR-A6 / GOV-09); does not define scoring bands or level-mapping rules, none of which exist in any source. **All honoured — `retake` stays forbidden, no fee/price/amount column exists on any authorized table, and §20.6 rules the recommended level recorded rather than derived precisely so that no mapping is invented. §20.10 lists seven further items left undecided.**
**15. Risk if implemented incorrectly** Splitting ownership without a precedence rule produces the same three-way ambiguity in code that CR-A5 records in the documents. **Mitigated by §20.5** — five numbered precedence rules: the flag decides whether the gate fires and the record whether it is satisfied, neither reading the other's tables; the flag is evaluated at confirmation time and the value used is recorded; a recorded result is never deleted; where flag and record disagree neither overrides the other; Assessment and Enrollment are not participants.
**16. Expected token/context scope** **S**

---

### GOV-04 — GD-1: rule the billing cadence

**1. Act ID** GOV-04
**2. Domain** Finance / governance
**3. Objective** Rule between the documented monthly-per-active-enrollment model and the shipped one-shot-at-contract-creation model.
**4. Product Truth sections used** §15.3, §15.4, §17.4, §26 (Billing cadence), §27 Tier 1, §29 OD-6
**5. Owner decisions required** **Yes — wholly undecided.** OD-6 explicitly withheld resolution. Option (a) ratify one-shot and formally retire BR-FIN-001/003/006/013–015; option (b) ratify monthly billing and schedule it as a new ADR.
**6. ADR/governance dependency** Amends or extends ADR-035. Must name the BR-FIN rules it retires or reinstates, one by one.
**7. Backend changes** None
**8. Frontend changes** None
**9. Database/migration changes** None
**10. Permissions required** None
**11. Tests required** None
**12. Acceptance criteria** One model is named; every BR-FIN rule listed in §15.3 is explicitly retired or reinstated; the invoice line-item question (TUITION / BOOKS / MATERIALS / ACTIVITIES, BR-FIN-007) is ruled with it, since Product Truth ties them together.
**13. Dependencies on previous acts** None
**14. Explicit non-goals** Does not decide pricing (GOV-05); does not decide discounts (GOV-10); does not touch cash or change (GOV-06).
**15. Risk if implemented incorrectly** This is the highest-priority Finance ruling. Every absent capability downstream — outstanding, aging, overdue, reminders, delinquency, installments, pro-ration, carry-forward — is a consequence of it, so a partial ruling blocks the same work twice.
**16. Expected token/context scope** **M** — the rule inventory is large.

---

### GOV-05 — GD-3 / GD-4: rule pricing ownership and the price carrier

**1. Act ID** GOV-05
**2. Domain** Pricing / governance
**3. Objective** Decide whether a price producer is built or pricing formally stays manual, and name the artifact that carries price with an explicit precedence rule if more than one may.
**4. Product Truth sections used** §8.2 G-4, §13.3, §17.1, §17.2, §26 (pricing rows), §27 Tier 2, §29 OD-7
**5. Owner decisions required** **Yes — wholly undecided.** OD-7 withheld resolution.
**6. ADR/governance dependency** Reconciles BD-005, BR-FIN-035, ADR-030, ADR-035 and ADR-044 Q7, which have re-ratified "Group owns pricing" four times while no price column exists anywhere.
**7. Backend changes** None
**8. Frontend changes** None
**9. Database/migration changes** None
**10. Permissions required** Must state who may set a price.
**11. Tests required** None
**12. Acceptance criteria** Producer decided; carrier named; precedence rule stated if Group and Book Product/Package may both carry price; if pricing stays manual, that is recorded as the product model so the four re-ratifications stop being cited as pending work.
**13. Dependencies on previous acts** None
**14. Explicit non-goals** Does not decide discounts, sibling or otherwise; does not decide book sale, stock or purchase history, which is a separate NOT_DECIDED capability family; does not decide billing cadence.
**15. Risk if implemented incorrectly** Two carriers without precedence produces silent price divergence with no audit trail — the exact condition §17.1 already records for manual contract literals.
**16. Expected token/context scope** **M**

---

### GOV-06 — PT-C1: Financial Operations Discovery (the planned KB-005)

**1. Act ID** GOV-06
**2. Domain** Financial Operations / governance discovery
**3. Objective** Decide whether school-side money-out — cash register, change, cash movements, expenses, teacher compensation, payroll, compensation policy, treasury — is in the product at all, and if so, in which bounded context.
**4. Product Truth sections used** §18.1–§18.4, §25 PT-C1/PT-C3/PT-C4, §26 (cash, expenses, compensation rows), §27 Tier 1, §29 OD-4
**5. Owner decisions required** **Yes.** OD-4 affirmed the primary-source evidence and explicitly withheld resolution. Options per §18.2: (a) authorize the Discovery leading to a Financial Operations BC; (b) formally record permanent exclusion and amend manifesto §9; (c) authorize a reduced slice, most plausibly Cash Register plus Change.
**6. ADR/governance dependency** Produces the KB-005 that T1 named and that does not exist (PT-C6). Interacts with ADR-035 R-2/R-4 and ADR-044 Q16, neither of which is superseded by OD-4.
**7. Backend changes** None
**8. Frontend changes** None
**9. Database/migration changes** None
**10. Permissions required** Must state whether a `payroll.*` or `treasury.*` vocabulary is created — currently deliberately absent.
**11. Tests required** None
**12. Acceptance criteria** The ruling states in terms that none of this may be inserted into the AR Finance BC (OD-4); the rejected CashSession island architecture is named as **not** the starting point (§18.4); the compensation model is read from T1 164,124–164,181 rather than treated as greenfield (PT-C3); change (الفكة) is addressed explicitly, since it is the one seam touching certified payment code (PT-C4); BR-FIN-029 is ruled or explicitly deferred to GOV-10.
**13. Dependencies on previous acts** None, but cleaner after GOV-04, because the AR boundary should be settled before a second money context is drawn beside it.
**14. Explicit non-goals** Not accounting, not a general ledger, not double-entry, not tax reporting — all OUT_OF_SCOPE per T1, manifesto and ADR-035; does not resurrect the rejected island.
**15. Risk if implemented incorrectly** This is the single largest scope question facing the product. Grafting any of it onto AR contradicts OD-4 and ADR-035 simultaneously; starting from the rejected island contradicts §18.4.
**16. Expected token/context scope** **L** — a discovery pack, not a one-page ADR.

---

### GOV-07 — PT-C2: Operations Center authorization (owner-only)

**1. Act ID** GOV-07
**2. Domain** Operations Center / governance
**3. Objective** Obtain an explicit owner authorization, deferral with a target, or abandonment for the Operations Center.
**4. Product Truth sections used** §21.1, §26 (four-layer architecture, work queue), §27 Tier 1, §29 OD-5
**5. Owner decisions required** **Yes, and only the owner may open it.** OD-5 withheld authorization explicitly. No governance act may take this decision in the meantime.
**6. ADR/governance dependency** Would produce the ADR-023 that T1 named and that does not exist in the ERP chain.
**7. Backend changes** None
**8. Frontend changes** None
**9. Database/migration changes** None
**10. Permissions required** None yet
**11. Tests required** None
**12. Acceptance criteria** One of the three outcomes is recorded with a date; if authorized, the act notes the dependency chain §21.1 records — the Reception queue is largely the Admission pipeline (GOV-01), the Manager queue is group recommendations (GOV-01) plus compensation approvals (GOV-06), and the Accountant queue is almost entirely GOV-06 — so it cannot be scoped before those land.
**13. Dependencies on previous acts** Cannot be *scoped* before GOV-01 and GOV-06, even if the authorization itself arrives earlier.
**14. Explicit non-goals** No partial approximation may be built in the meantime — no task lists, "my tasks" panels, approval queues or reminder surfaces bolted onto Reception or the Dashboard.
**15. Risk if implemented incorrectly** Approximating it inside an existing workspace asserts a decision the owner reserved, and would have to be unbuilt.
**16. Expected token/context scope** **XS** for the authorization; **L** for the ADR-023 that follows if authorized.

---

### GOV-08 — GD-5 / GD-6: canonical roles and salary visibility

**1. Act ID** GOV-08
**2. Domain** Identity / RBAC / governance
**3. Objective** Decide whether Receptionist, Cashier and Academic Coordinator are seeded canonical roles or left to each school; and decide who may read compensation.
**4. Product Truth sections used** §9 T-8, §19 R-4…R-8, §26 (canonical roles, salary visibility), §27 Tier 3
**5. Owner decisions required** **Yes, both.**
**6. ADR/governance dependency** GD-6 requires a permission-vocabulary decision, because R-8 makes new vocabulary OUT_OF_SCOPE without governance. Splitting salary visibility from `teachers.view` is exactly such new vocabulary.
**7. Backend changes** None in this act; a seed act and a permission act would follow.
**8. Frontend changes** None
**9. Database/migration changes** None
**10. Permissions required** The act *defines* whether a new code may exist.
**11. Tests required** None
**12. Acceptance criteria** The two gaps stay separated as §19 requires — a missing *role* is fixed by a seed, a missing *permission* needs vocabulary authorization; GD-6 names the code if one is authorized; the live defect is stated plainly, that `teachers.salary` is readable by any holder of `teachers.view` and Teacher holds it.
**13. Dependencies on previous acts** None
**14. Explicit non-goals** Does not create role-specific workspaces beyond what ships; does not touch compensation *rules*, which are GOV-06.
**15. Risk if implemented incorrectly** This is the only place compensation data surfaces today and it is ungated. Seeding roles without ruling GD-6 spreads the defect to more principals.
**16. Expected token/context scope** **S**

---

### GOV-09 — GD-8 / GD-A6: registration-wizard payment and the placement fee

**1. Act ID** GOV-09
**2. Domain** Registration / Finance boundary / governance
**3. Objective** Rule CR-13 — whether step 4 of the wizard may collect payment — and CR-A6 — which act the 500 DA placement fee attaches to.
**4. Product Truth sections used** §5, §5.1, §6.3, §17.2, §26 (payment during registration, placement fee), §27 Tier 2 and Tier 3, §29 OD-1 and OD-2
**5. Owner decisions required** **Yes, both.** §29 OD-1 reaffirmed that *preliminary registration* takes no money but explicitly did **not** classify whether step 4 of the shipped wizard is preliminary registration or confirmation, so CR-13 survives untouched.
**6. ADR/governance dependency** GD-8 amends Blueprint V2 §10 if the payment step is ratified. GD-A6 must state which act the fee attaches to, since "registration is free" and a placement-test fee are reconcilable only if the fee attaches to the test.
**7. Backend changes** None
**8. Frontend changes** None
**9. Database/migration changes** None
**10. Permissions required** None
**11. Tests required** None
**12. Acceptance criteria** Step 4 is classified as preliminary registration or as confirmation; the fee attachment point is named; both rulings state their consequence for the free-registration rule so no UI has to guess.
**13. Dependencies on previous acts** GD-A6 is cleaner after GOV-03, since the fee follows the owner of the test.
**14. Explicit non-goals** Does not harden the wizard into a saga and does not remove the payment step — §27 records that either move presumes the ruling.
**15. Risk if implemented incorrectly** Any UI statement that registration is free or paid, made before this ruling, is a claim the product cannot currently honour on both intake paths.
**16. Expected token/context scope** **S**

---

### GOV-10 — GD-7 / GD-9 / GD-12 / E-14 / CR-11: the remaining Finance rulings

**1. Act ID** GOV-10
**2. Domain** Finance / governance
**3. Objective** Rule the discount audit fields (GD-7), BR-FIN-029 (GD-9), the sibling discount (GD-12), the payer model (E-14), and the receipt generation policy (CR-11).
**4. Product Truth sections used** §15.4, §16.1–§16.2, §17.3, §18.3, §26, §27 Tier 3, §29 OD-8
**5. Owner decisions required** **Yes, all five.** OD-8 confirmed that Guardian to 1..N does **not** decide family billing, the sibling discount, or who pays.
**6. ADR/governance dependency** GD-7 either restores the BR-FIN-032 actor and reason fields additively or withdraws the rule. GD-9 either withdraws BR-FIN-029 explicitly or reinstates it. CR-11 reconciles the BR-FIN-011 "every payment" rule against ADR-045 on-demand generation.
**7. Backend changes** None
**8. Frontend changes** None
**9. Database/migration changes** None
**10. Permissions required** None
**11. Tests required** None
**12. Acceptance criteria** Each of the five is ruled or explicitly deferred with a reason; GD-7 acknowledges that money is reduced today with no recorded reason, which is an audit gap rather than a missing feature; GD-12 specifies or excludes, and does not infer a rule from OD-3.
**13. Dependencies on previous acts** GD-12 is only meaningful after GOV-02, since a sibling cannot be derived without a guardian owner. **GOV-02 landed 2026-08-24 (ADR-037 §18): siblings are now *derivable* — a query over `student_guardians`. That satisfies the dependency and nothing more. §18.7 grants no discount hook at any percentage, and GD-12 remains an owner decision.**
**14. Explicit non-goals** Does not create family billing, which has no rule content and is contradicted by the field evidence of three separate receipts; does not prototype a family account, which §16.2 forbids in terms.
**15. Risk if implemented incorrectly** Inferring a sibling discount from the guardian relationship is the single most likely scope leak in this plan, and OD-8 exists to prevent it.
**16. Expected token/context scope** **M**

---

### GOV-11 — GD-10: authorize the teacher-assignment API slice

**1. Act ID** GOV-11
**2. Domain** Group / Teacher / governance
**3. Objective** Authorize the API and UI slice over the already-decided, already-modelled Group-owns-teacher-assignment capability.
**4. Product Truth sections used** §8.2 G-5, §9 T-2 and T-4, §21.2 (coordinator staffing), §26 (teacher assignment)
**5. Owner decisions required** **None.** The product decision is DECIDED (BD-005). This is an implementation authorization, not a product ruling — the domain and the `group_teacher_assignment` table already exist with zero rows, no API and no UI.
**6. ADR/governance dependency** A short authorization act in the style of the existing operational-authorization ratifications. Must state whether `teaching.*` or `groups.*` gates assignment, since no new vocabulary may be created without a decision (R-8).
**7. Backend changes** None in this act.
**8. Frontend changes** None in this act.
**9. Database/migration changes** None
**10. Permissions required** The act names the gate.
**11. Tests required** None
**12. Acceptance criteria** The slice is authorized and the permission gate is named; the act states that making "who teaches Group A?" answerable is the acceptance target, since that is the core staffing job of the coordinator and is impossible today.
**13. Dependencies on previous acts** None
**14. Explicit non-goals** Does not touch teacher compensation (GOV-06); does not touch salary visibility (GOV-08); does not create a Scheduling BC.
**15. Risk if implemented incorrectly** Creating new permission vocabulary without naming it here reintroduces the R-8 violation this plan is trying to avoid.
**16. Expected token/context scope** **XS**

---

### GOV-12 — GD-13 / PT-C5 / PT-C6: documentation synchronization authorization

**1. Act ID** GOV-12
**2. Domain** Governance hygiene
**3. Objective** Authorize a docs-only synchronization act, and resolve the four named-but-absent authorities.
**4. Product Truth sections used** §25 PT-C5, §25 PT-C6, §26 (documentation currency), §27 Tier 3
**5. Owner decisions required** **None of product substance** — this is an authorization to correct stale documents.
**6. ADR/governance dependency** None. The output is permission to run ACT-15.
**7. Backend changes** None
**8. Frontend changes** None
**9. Database/migration changes** None
**10. Permissions required** None
**11. Tests required** None
**12. Acceptance criteria** The docs-only act is authorized with the constraint that corrections are **appended as dated post-act sections**, never rewritten in place; each of the four absent authorities — `EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md`, `chat[1].html`, KB-005, ADR-023 — is produced, located, or declared absent so it stops being cited.
**13. Dependencies on previous acts** None. Best run *after* GOV-01 through GOV-11 so the synchronization captures their outcomes in one pass rather than several.
**14. Explicit non-goals** Changes no code and no product position; a stale document is corrected, not re-decided.
**15. Risk if implemented incorrectly** Rewriting history in place destroys the record of what was true when a decision was taken — the failure mode Product Truth guards against throughout.
**16. Expected token/context scope** **S** for the authorization.

---

### Phase 0 summary

| | |
|---|---|
| **What can be implemented now** | All twelve. They are documents. GOV-01 and GOV-11 require no new product decision at all — GOV-01 records a ruling already made, GOV-11 authorizes a slice over an already-decided capability. **Both are now ratified: GOV-11 (teacher-assignment slice) and GOV-01 (ADR-033 §19, Amendment A1, 2026-08-24).** **GOV-03 is likewise ratified (ADR-033 §20, Amendment A2, 2026-08-24)** — OD-2 left the ownership question "explicitly to architecture", making it a T3 act needing no new owner decision, and the same reading applied to **GOV-02**, whose field 5 is also "None … the remaining question is architectural": **GOV-02 has now landed as well (ADR-037 §18, Amendment A1, 2026-08-24) — guardian identity is owned by the Students BC, which unblocks Phase 8.** So four of the twelve are ratified: GOV-11, GOV-01, GOV-03, GOV-02. The remaining eight each need an actual owner decision (OD-4 through OD-7 were explicitly withheld) and cannot be performed on anyone else's authority. |
| **What is blocked** | Nothing in this phase. The *scoping* of GOV-07 is blocked by GOV-01 and GOV-06 even if the authorization itself arrives earlier. **GOV-01 has landed, so GOV-07's scoping now waits on GOV-06 alone.** |
| **What must be decided first** | Nothing precedes Phase 0. This is where every decision the rest of the plan waits on is taken. |

---

## PHASE 1 — CORRECTNESS: STOP THE LIVE DEFECTS

**READY.** Three acts, none of which touches a contested decision. They come first because two of them are live wrong-data risks, and correctness precedes every other axis in the optimization order this plan was given.

Product Truth classifies all three as safe (§27, adopted verbatim into §30). The §30 caution applies throughout: these are presentation and identity work only. Rendering an existing status readably is hygiene; introducing a status that does not exist is pipeline work and is forbidden until GOV-01.

---

### ACT-01 — Retire the legacy `/attendance` route

**1. Act ID** ACT-01
**2. Domain** Attendance / frontend routing
**3. Objective** Redirect the legacy `/attendance` route to the attendance workspace so the workspace is the only primary attendance surface, as §11 A-4 already decided.
**4. Product Truth sections used** §11 A-4, §23 P-03, §27 safe list item 1, §30 safe list item 1
**5. Owner decisions required** **None.** A-4 is DECIDED and the current route violates it.
**6. ADR/governance dependency** None. ADR-032 already fixes the actor model; this act changes no rule.
**7. Backend changes** None.
**8. Frontend changes** `frontend/src/App.tsx:122` — replace the `<Attendance />` element on `/attendance` with a redirect to `/attendance/workspace`. Retire or delete `frontend/src/screens/Attendance.tsx` and its imports once nothing references it. Check `AppShell.tsx` navigation for any link pointing at the legacy path.
**9. Database/migration changes** None.
**10. Permissions required** None new. The workspace is already gated by the same `attendance.*` codes.
**11. Tests required** A routing test asserting `/attendance` lands on the workspace; update `AppShell.test.tsx` if a nav assertion references the legacy route; the existing `AttendanceWorkspace.test.tsx` must still pass unchanged.
**12. Acceptance criteria** No route renders the legacy screen; deep links to `/attendance` reach the workspace with no dead end; no UUID slice is presented as a primary label anywhere in the attendance path, because the legacy screen was the source of that violation; the full frontend test suite passes.
**13. Dependencies on previous acts** None. This is the only act in the plan with no upstream dependency of any kind.
**14. Explicit non-goals** Does not add bulk atomic save (A-6, still MISSING, a separate act); does not touch attendance corrections (OUT_OF_SCOPE, rejected vocabulary); does not change who may record attendance.
**15. Risk if implemented incorrectly** The legacy screen shows UUID slices as primary labels for sessions, enrollments and students. Product Truth calls this a wrong-student data-entry risk and a P0 defect. Leaving a reachable path to it leaves the risk live; deleting the screen without redirecting breaks bookmarks.
**16. Expected token/context scope** **XS**

---

### ACT-02 — Honest placeholders: no raw UUID as a primary label

**1. Act ID** ACT-02
**2. Domain** Cross-cutting UX / Admission, Assessment, Student 360
**3. Objective** Replace every raw UUID used as a primary label with a name, or with an honest placeholder plus the next action, as P-06 requires.
**4. Product Truth sections used** §12 AS-6, §14 S360-6, §23 P-06, §27 safe list item 3, §30 safe list item 3 and its caution
**5. Owner decisions required** **None.** P-06 is DECIDED and violated in three named places.
**6. ADR/governance dependency** None.
**7. Backend changes** None. This must be closed at the presentation boundary. Where a name is genuinely unavailable because the caller lacks `students.view`, the placeholder is the correct answer, not a widened API.
**8. Frontend changes** `frontend/src/screens/AdmissionDetail.tsx` — the applicant, program and level identifiers currently rendered as UUID slices. `frontend/src/screens/AssessmentDetail.tsx` — the grading roster fallback that shows a UUID slice when the grader lacks `students.view`. The attendance block inside `frontend/src/screens/StudentDetail.tsx`. Placeholder shape per P-06: an em dash, a short note saying why the name is unavailable, and the next action where one exists.
**9. Database/migration changes** None.
**10. Permissions required** None new. The point of the placeholder is to behave correctly for a principal who lacks `students.view`, not to grant it.
**11. Tests required** A rendering test per surface asserting no 36-character UUID appears as a primary label; specifically a test for the grader-without-`students.view` path, since that is the documented AS-6 defect; existing `StudentDetail.test.tsx` and `Admission.test.tsx` must pass.
**12. Acceptance criteria** None of the three surfaces renders a UUID as primary content; each fallback states why the value is missing; no new API call is introduced to obtain a name the caller is not permitted to see; a permissionless render degrades to a placeholder rather than an identifier.
**13. Dependencies on previous acts** ACT-01 should land first, because retiring the legacy attendance screen removes one class of violation and avoids fixing a surface that is about to disappear.
**14. Explicit non-goals** Does not add any new field to Admission (that is ACT-04 and ACT-05); does not add a status label (ACT-03); does not restructure Student 360 into tabs (S360-2, a separate UX act).
**15. Risk if implemented incorrectly** Fetching names through a wider permission to avoid a placeholder converts a display defect into an authorization defect. The placeholder is the correct behaviour, not a degraded one.
**16. Expected token/context scope** **S**

---

### ACT-03 — Human-readable status labels at the presentation boundary

**1. Act ID** ACT-03
**2. Domain** Cross-cutting UX
**3. Objective** Render internal enum tokens as human labels, so `NEW` reads as "New request" and no screen shows a raw token.
**4. Product Truth sections used** §23 P-11, §13.2 (human labels everywhere), §27 safe list item 4, §30 safe list item 4 and its caution
**5. Owner decisions required** **None.** P-11 is DECIDED and partially violated.
**6. ADR/governance dependency** None — **provided the act maps only statuses that exist today.** The Admission lifecycle in code is `NEW`, `ENROLLED`, `CANCELLED`. Adding a label for `WAITING`, `CONTACTED`, `DEFERRED` or any other pipeline state is Phase 6 work and is forbidden until GOV-01, because a label for a state the system cannot enter asserts a capability that does not exist.
**7. Backend changes** None. The API serializes the enum name-token verbatim by design; that contract does not change.
**8. Frontend changes** A label map at the presentation boundary, most naturally beside the existing badge-variant map in `frontend/src/components/ui.tsx`. Applied to the Admission list and detail screens, and to any other surface rendering a bare token.
**9. Database/migration changes** None.
**10. Permissions required** None.
**11. Tests required** A test asserting the label rather than the token renders for each of the three live Admission statuses; a guard test asserting the map contains no state outside the shipped enum, which is what keeps this act inside its boundary.
**12. Acceptance criteria** No shipped screen displays a raw enum token as user-facing text; the map covers exactly the statuses the backend can produce and no others; the API contract is unchanged.
**13. Dependencies on previous acts** None strictly; best batched with ACT-02, since both touch the same Admission screens and would otherwise conflict.
**14. Explicit non-goals** Introduces no new status; does not touch the `OVERPAID` dead branch in `financeFormat.ts`, which is ACT-16; does not translate labels into Arabic, since the full RTL shell flip is OUT_OF_SCOPE for V1 (P-12).
**15. Risk if implemented incorrectly** Adding labels for pipeline states that ADR-033 still forbids is the most likely scope leak in Phase 1, and §30 flags this act by name for exactly that reason.
**16. Expected token/context scope** **XS**

---

### Phase 1 summary

| | |
|---|---|
| **What can be implemented now** | All three. None depends on a governance ruling. |
| **What is blocked** | Nothing. |
| **What must be decided first** | Nothing — but ACT-03 must be held to the three statuses that exist today. Every additional Admission state waits on GOV-01. |

---

## PHASE 2 — DOMAIN BOUNDARY AND DATA INTEGRITY: THE ADMISSION RECORD

**READY.** Three acts that repair the Admission *record* without touching the Admission *workflow*. This distinction is the whole reason the phase exists: the workflow is owner-decided and blocked behind GOV-01, but the record the workflow will eventually carry has three defects that are independent of it — a lost Arabic name, an untraceable handoff, and write-only notes.

Each act here is additive, is named on the Product Truth safe list, and would have to be done regardless of how GOV-01 rules, because none of them adds a state, a command, or a vocabulary term that ADR-033 forbids.

---

### ACT-04 — Arabic name fields on Admission, mirroring the Student BC

**1. Act ID** ACT-04
**2. Domain** Admission (backend vertical slice)
**3. Objective** Capture and return the applicant's Arabic name on the Admission BC, exactly as the Student BC already does, so a name taken in Arabic at the counter is not lost when the person arrives through Admission.
**4. Product Truth sections used** §3.3, §14 S360-4, §23 P-07, §23 (Arabic identity, verified), §27 safe list item 6, §30 safe list item 6 and its caution
**5. Owner decisions required** **None.** P-07 is DECIDED and implemented end to end in the Student context. Product Truth records Admission as the one place it is absent, and states plainly that this is backend work needing no product decision because the Student BC sets the precedent.
**6. ADR/governance dependency** **None new.** ADR-028 requires schema changes to be additive-only, which this is. It creates no permission vocabulary, no state, and no command name — so ADR-033's freeze is untouched.
**7. Backend changes** Mirror the Student BC slice, which is the reference implementation and should be copied rather than reinvented. Domain entity `app/domains/admission/entities/admission_request.py`; the created event; the command and DTO in `app/application/admission/`; the handler; `app/infrastructure/persistence/admission/admission_requests_table.py` and its mapper; `app/schemas/admission.py`. Note that `AdmissionRequestCreate` sets `extra="forbid"`, which is precisely why this cannot be closed in the frontend — an unknown field is rejected at the schema boundary.
**8. Frontend changes** Optional in this act and better deferred to ACT-13, so the backend slice can ship and be tested on its own. When it lands: `dir="rtl" lang="ar"` on the inputs, Latin primary with Arabic secondary on display, per the four existing Student surfaces.
**9. Database/migration changes** **One additive migration** adding nullable `first_name_ar` and `last_name_ar` to `admission_requests`. The Student precedent is `d4e5f6a7b8c9_add_student_arabic_name_fields.py`, which is currently head — this migration chains from it. Nullable is required: existing rows have no Arabic name and must stay valid.
**10. Permissions required** None new. `admission.view` and `admission.create` already gate the endpoints.
**11. Tests required** Mirror the four Student test files: a domain test, an application test, a repository test, and a migration test. Plus an API test asserting the fields round-trip, and one asserting that a request created without them still succeeds.
**12. Acceptance criteria** An Arabic name entered at Admission survives the round trip; an admission request created without one is still valid; the migration is additive and reversible; no auto-translation anywhere, which P-07 forbids in terms; `alembic heads` remains single after the migration is added.
**13. Dependencies on previous acts** None functionally. Sequenced after Phase 1 because correctness precedes data-model work, not because of a code dependency.
**14. Explicit non-goals** Does **not** add Arabic fields for the guardian — the guardian is not an entity in Admission and cannot become one before GOV-02; the existing free-text `guardian_name` column is untouched. **Still true after GOV-02 (2026-08-24), and for a stronger reason: ADR-037 §18 places guardian identity in the *Students* BC, so the Arabic guardian name is `guardians.full_name_ar` and belongs to ACT-26/ACT-27 — never to a column on `admission_requests`, which §18.6 leaves untouched.** Does not add a pipeline state. Does not add the placement flag. Does not touch the student the request may eventually produce.
**15. Risk if implemented incorrectly** Making the columns NOT NULL breaks every existing row and violates the additive-only rule. Adding a guardian Arabic name quietly begins modelling a guardian entity, which is blocked behind GOV-02 and would have to be unbuilt. **Unchanged by GOV-02: a guardian Arabic *column on the admission request* is now forbidden outright, not merely blocked — §18.6 retains the two free-text columns as-is and §18.8 keeps guardian attributes off Admission.**
**16. Expected token/context scope** **M** — a full backend slice across seven files plus a migration, with an existing reference implementation to copy.

---

### ACT-05 — Forward traceability: `enrollment_id` on the admission request

**1. Act ID** ACT-05
**2. Domain** Admission / Enrollment boundary (backend vertical slice)
**3. Objective** Record on the admission request which enrollment it produced, so a converted admission links forward to its result.
**4. Product Truth sections used** §7 E-1, E-3, E-4; §26 (Enrollment handoff); §27 safe list item 7; §29 OD-1; §30 item 7
**5. Owner decisions required** **None.** §30 item 7 classifies the enrollment handoff as owner-decided, already honoured, and names `enrollment_id` traceability as one of two safe corrections. E-4 records the gap: there is no `enrollment_id` on `admission_requests`, and the detail screen links to the *student* rather than to the enrollment.
**6. ADR/governance dependency** **None new.** This strengthens ADR-033 §8 rather than amending it. The handoff direction is unchanged: Admission still never writes enrollment persistence — it records a reference to a row the Enrollment BC created.
**7. Backend changes** Add the reference field through the same layers as ACT-04: entity, event, DTO, command, mapper, table, schema. The natural write point is the existing `POST /admission-requests/{id}/enroll` confirmation intake, which already receives `enrollment_id` in `EnrollmentConfirmationCreate` and currently discards it as an anchor. Expose it read-only on `AdmissionRequestResponse`.
**8. Frontend changes** Deferred to ACT-13. When it lands, `AdmissionDetail.tsx` should link forward to the enrollment as well as to the student.
**9. Database/migration changes** **One additive migration** adding a nullable `enrollment_id` column to `admission_requests`. Nullable is mandatory — requests that were never enrolled, and every historical row, have no value. Follow the existing convention in that table: FKs live in PostgreSQL, and the core table mirrors shapes only.
**10. Permissions required** None new. `admission.enroll` already gates the write; `admission.view` gates the read.
**11. Tests required** An application test that confirming an enrollment records the reference; an API test that the field is returned; a migration test; a test that a cancelled or still-open request keeps a null value; a test that Admission performs no write against enrollment tables, protecting E-1.
**12. Acceptance criteria** A converted admission carries the id of the enrollment it produced; the value is written only through the existing confirmation intake; Admission still imports nothing from the Enrollment write side; historical rows remain valid.
**13. Dependencies on previous acts** Best after ACT-04, which touches the same seven files. Running them in either order is correct; running them simultaneously in two sessions is not.
**14. Explicit non-goals** Does **not** invert the handoff ordering. E-3 records that the shipped intake requires the enrollment to already exist, making the ordering reversed relative to the documented Admission-requests-then-Enrollment-creates flow. Correcting the ordering is Phase 6 work under GOV-01, because it changes the workflow rather than the record. This act adds traceability to the ordering that ships today.
**15. Risk if implemented incorrectly** Writing to the enrollment side from Admission breaks E-1, the single most consistently honoured boundary in the product. Making the column NOT NULL invalidates every non-enrolled request.
**16. Expected token/context scope** **M**

---

### ACT-06 — `GET /admission-requests/{id}/notes`: make notes readable

**1. Act ID** ACT-06
**2. Domain** Admission (backend, read side)
**3. Objective** Add the missing read endpoint for admission notes, which are currently write-only.
**4. Product Truth sections used** §3.3, §27 safe list item 8, §30 safe list item 8
**5. Owner decisions required** **None.** Product Truth classifies this as a defect against BR-108 rather than a contested capability. The note is created, persisted and returned on write, and can never be read again.
**6. ADR/governance dependency** **None new.** The notes table, repository, DTO and write endpoint all exist and are ratified. This adds the read half of a shipped capability.
**7. Backend changes** A list query and handler beside the existing `AddAdmissionNoteHandler` in `app/application/admission/`; one `GET` route in `app/api/v1/admission.py` returning `list[AdmissionNoteResponse]`. The existing `_probe_request_owned` helper must be reused so a cross-tenant read returns 403 and a missing request returns 404, matching every other route on the router.
**8. Frontend changes** Deferred to ACT-13, which surfaces the note history on `AdmissionDetail`.
**9. Database/migration changes** **None.** The table exists.
**10. Permissions required** `admission.view` — already seeded, no new vocabulary.
**11. Tests required** An API test for the happy path; a tenant-isolation test asserting 403 rather than 404 or data for a foreign request, per ID-008A; a 404 test for a missing request; an empty-list test; an authorization test asserting a principal without `admission.view` is refused.
**12. Acceptance criteria** Notes written through the existing endpoint are readable; ordering is deterministic; the ownership probe behaves identically to the other five routes; no note content is exposed across tenants.
**13. Dependencies on previous acts** None. This is the smallest and most independent of the three Phase 2 acts and shares no files with ACT-04 or ACT-05 beyond the router.
**14. Explicit non-goals** Does not make notes editable or deletable — history is never silently deleted (OD-1), and no source authorizes mutation. Does not turn notes into contact attempts: a note is free text, whereas a contact attempt is structured business history with date, user, result and next follow-up, and that is Phase 6 work blocked by GOV-01. Conflating the two would build the forbidden capability under a permitted name.
**15. Risk if implemented incorrectly** Using notes as a substitute for contact history is the subtlest scope leak available in this phase — it would deliver a shape of the blocked capability without the ADR amendment, and would then have to be migrated or unbuilt. Omitting the ownership probe leaks note content across tenants.
**16. Expected token/context scope** **S**

---

### Phase 2 summary

| | |
|---|---|
| **What can be implemented now** | All three. Each is additive, on the Product Truth safe list, and independent of how GOV-01 rules. |
| **What is blocked** | The Admission *workflow* — states, contact attempts, follow-up dates, recommendation, management decision. Nothing in this phase touches it. |
| **What must be decided first** | Nothing for these three. Everything else in Admission waits on GOV-01. |

---

## PHASE 3 — WORKFLOW INTEGRITY

**READY.** Two acts about a workflow behaving honestly, rather than about which workflow exists. The first makes partial failure visible instead of silent; the second makes a role's default view match what that role is permitted to do.

---

### ACT-07 — Resume affordance on the registration wizard

**1. Act ID** ACT-07
**2. Domain** Registration / frontend
**3. Objective** When the five-step wizard fails partway, tell the operator exactly what was created and what was not, and offer a way forward.
**4. Product Truth sections used** §5, §21.2, §23 P-01, §27 safe list item 2, §30 safe list item 2
**5. Owner decisions required** **None.** Product Truth marks this safe explicitly and gives the reason: it is independent of GD-8, because partial failure is possible whichever way the payment question is ruled.
**6. ADR/governance dependency** None. This changes no rule and no endpoint.
**7. Backend changes** **None, deliberately.** Hardening the wizard into a saga or a transactional endpoint is forbidden — §27 records that this move presumes the GD-8 ruling. This act reports the outcome of the calls the wizard already makes.
**8. Frontend changes** `frontend/src/screens/RegistrationWizard.tsx`. Track which of the sequential creates succeeded; on failure, render a summary naming each artifact as created or not created, with the identifier where one exists, and a next action — resume from the failed step, or navigate to what was created.
**9. Database/migration changes** None.
**10. Permissions required** None new.
**11. Tests required** A test per failure point asserting the summary names the correct artifacts on both sides of the boundary; a test that a successful run is unchanged; a test that the summary itself never claims something was created when the call failed.
**12. Acceptance criteria** No failure path leaves the operator without knowing what exists; the summary is derived from actual call outcomes, never from optimistic assumption; no new backend call and no transactional wrapper is introduced.
**13. Dependencies on previous acts** None functionally. Best after ACT-03, since the summary should use human labels rather than tokens.
**14. Explicit non-goals** Does **not** remove the step-4 payment field, and does **not** harden the flow into a saga — either move presumes GD-8 (GOV-09). Does not reconcile the two parallel intake paths, `/intake/new` and `/admissions/new`, which is CR-13 / GD-A8 territory and blocked.
**15. Risk if implemented incorrectly** A summary that reports intent rather than outcome is worse than no summary — it would assert the existence of records that failed to write. Adding a saga here silently resolves GD-8.
**16. Expected token/context scope** **S**

---

### ACT-08 — Teacher default "my lessons" filter on Schedule

**1. Act ID** ACT-08
**2. Domain** Schedule / frontend
**3. Objective** Default a teacher's schedule view to their own lessons, matching the decided intent that a teacher sees only their own lessons and groups.
**4. Product Truth sections used** §9 T-6, §10 S-4, §27 safe list item 5, §30 safe list item 5
**5. Owner decisions required** **None.** T-6 is DECIDED as intent and recorded as MISSING in implementation. S-4 marks it UX-only with no backend needed.
**6. ADR/governance dependency** None.
**7. Backend changes** **None.** `GET /lessons?teacher_id=` already exists — Product Truth verifies this twice.
**8. Frontend changes** `frontend/src/screens/Schedule.tsx` — when the current principal is a teacher, default the filter to their own id, while leaving the filter visible and changeable so the default is a convenience rather than a hidden gate.
**9. Database/migration changes** None.
**10. Permissions required** None new.
**11. Tests required** A test that a teacher principal lands on their own lessons by default; a test that a non-teacher principal is unaffected; a test that the filter remains user-changeable.
**12. Acceptance criteria** A teacher opening Schedule sees their own week first; no data is hidden that the principal is otherwise permitted to see, since this is a default rather than an authorization boundary; the existing `Schedule.test.tsx` passes.
**13. Dependencies on previous acts** None.
**14. Explicit non-goals** Does not create a Teacher workspace — §21.2 records "Teacher's day" as MISSING, and building it is Operations-Center-adjacent and blocked by GOV-07. Does not enforce visibility in the backend, which would be a permission change requiring governance. Does not touch the 100-lesson client week-scan bound (S-5), which is disclosed and carries no current risk at 9 live lessons.
**15. Risk if implemented incorrectly** Implementing this as a backend restriction rather than a UI default converts a convenience into an unratified permission change, and R-8 puts new permission behaviour behind governance.
**16. Expected token/context scope** **XS**

---

### Phase 3 summary

| | |
|---|---|
| **What can be implemented now** | Both acts. |
| **What is blocked** | Reconciling the two parallel intake paths (CR-13, GOV-09); the Teacher workspace (GOV-07). |
| **What must be decided first** | Nothing for these two — provided ACT-07 stays a reporting change and does not become a saga. |

---

## PHASE 4 — SERVER-SIDE CORRECTNESS

**READY.** Four acts moving work that the client should not be doing back to the server. These are correctness rather than performance acts: a client-side join over a permission-filtered list can silently produce a wrong total, and a per-row save loop can leave a half-recorded register.

---

### ACT-09 — Server-side lesson date filter

**1. Act ID** ACT-09
**2. Domain** Schedule / Lessons (backend read side)
**3. Objective** Add `?from=` and `?to=` to the lessons list endpoint so the weekly view queries a range instead of scanning.
**4. Product Truth sections used** §10 S-5, S-6; §27 safe list item 9; §30 safe list item 9
**5. Owner decisions required** **None.** S-6 is recorded as a small P1 backend gap.
**6. ADR/governance dependency** None. Adding optional query parameters to a shipped list endpoint creates no vocabulary and no rule.
**7. Backend changes** `backend/app/api/v1/lessons.py` — optional `from` and `to` parameters on the existing `GET ""` route, pushed into the query handler and the repository so filtering happens in SQL. Both optional, preserving the current unfiltered contract.
**8. Frontend changes** `frontend/src/screens/Schedule.tsx` — request the displayed week rather than scanning. This retires the disclosed 100-lesson client cap (S-5) as a side effect.
**9. Database/migration changes** None.
**10. Permissions required** None new.
**11. Tests required** An API test for each parameter and for both together; a test that omitting them preserves current behaviour exactly; a boundary test on inclusivity at both ends; a tenant-isolation test that the filter never widens scope.
**12. Acceptance criteria** A week view issues a bounded query; the unfiltered contract is unchanged; boundary semantics are documented on the route so client and server agree; no lesson from another tenant is reachable through the filter.
**13. Dependencies on previous acts** ACT-08 should land first — both touch `Schedule.tsx`, and doing the default filter before the range filter avoids a conflict.
**14. Explicit non-goals** Does not begin the Scheduling BC — recurrence, rooms, holidays, cancellations, make-up sessions and conflict detection are all NOT_DECIDED (S-2) and must not be approached under cover of a date filter.
**15. Risk if implemented incorrectly** Inconsistent boundary inclusivity between client and server drops or duplicates a day at the week edge, which on a Saturday-first Algerian week is a visible scheduling error.
**16. Expected token/context scope** **S**

---

### ACT-10 — Server-side enrollment group filter

**1. Act ID** ACT-10
**2. Domain** Enrollment (backend read side)
**3. Objective** Add `?group_id=` to the enrollments list endpoint so a group roster is a query rather than a client filter over every enrollment.
**4. Product Truth sections used** §7 E-5, §27 safe list item 9, §30 safe list item 9
**5. Owner decisions required** **None.**
**6. ADR/governance dependency** None.
**7. Backend changes** `backend/app/api/v1/enrollments.py` — an optional `group_id` parameter on `GET ""`, resolved through `enrollment_group_assignments`, which already owns the relationship (E-5).
**8. Frontend changes** `frontend/src/screens/GroupDetail.tsx` and `EnrollmentsList.tsx` — request the roster directly.
**9. Database/migration changes** None.
**10. Permissions required** None new — `enrollments.view` already gates the route.
**11. Tests required** An API test for the filter; a test that omitting it is unchanged; a test for a group with no enrollments; a tenant-isolation test; a test that a group id from another tenant returns no rows rather than an error confirming the group exists.
**12. Acceptance criteria** A roster is one bounded query; the unfiltered contract is unchanged; cross-tenant probing through the parameter yields nothing.
**13. Dependencies on previous acts** None.
**14. Explicit non-goals** Does not add capacity, thresholds or demand aggregation — G-2 and G-7 are NOT_DECIDED, and demand aggregation is blocked by GOV-01. A roster count is not a capacity check and must not grow into one.
**15. Risk if implemented incorrectly** Using the filter to display an occupancy figure against an invented capacity would build the NOT_DECIDED threshold rule as a side effect.
**16. Expected token/context scope** **S**

---

### ACT-11 — Server-side student-account aggregation, and the `OVERPAID` dead branch

**1. Act ID** ACT-11
**2. Domain** Finance (read model only)
**3. Objective** Move the student-account totals from a client-side join to a server-side aggregate, and delete the client-derived `OVERPAID` status the backend cannot produce.
**4. Product Truth sections used** §15.2 F-4, §15.4 (server-side aggregation MISSING; `financeFormat.ts` dead branch), §27 safe list item 9, §30 safe list item 9
**5. Owner decisions required** **None** — provided the aggregate computes only what the certified chain already supports.
**6. ADR/governance dependency** **A short engineering authorization is advisable**, not a product ruling, because this adds a read surface to a FROZEN context (ADR-035). The authorization should confirm that a read-only aggregate over existing contract, invoice and payment rows introduces no business rule and leaves Finance single-writer.
**7. Backend changes** A read-model endpoint returning per-student totals aggregated in SQL. Finance stays single-writer; this act writes nothing.
**8. Frontend changes** `frontend/src/screens/StudentAccounts.tsx` — consume the aggregate rather than joining client-side. `frontend/src/api/financeFormat.ts` — remove the `remaining < 0` to `OVERPAID` branch and the `FinStatus` member; `frontend/src/components/ui.tsx:45` — remove the `OVERPAID` badge variant; `StudentAccounts.tsx:39` — remove the filter option.
**9. Database/migration changes** None.
**10. Permissions required** `finance.contract_view`, `finance.invoice_view` and `finance.payment_view` as appropriate — all seeded. **No new code.** The aggregate must not reveal a total a principal could not assemble from rows it is already permitted to read.
**11. Tests required** An aggregation test against known rows; a test that a principal lacking a finance permission cannot obtain the corresponding figure through the aggregate; a tenant-isolation test; a test that `OVERPAID` is unreachable, which is safe because F-4 makes overpayment impossible by the `amount <= balance` invariant; existing `StudentAccounts.test.tsx` and `Finance.test.tsx` must pass.
**12. Acceptance criteria** Totals are computed server-side and match the previous client join exactly; the dead `OVERPAID` branch is gone from all three files; no new status, state or field is introduced; Finance writes nothing.
**13. Dependencies on previous acts** None functionally.
**14. Explicit non-goals** Computes **no** outstanding, aging, overdue, delinquency, reminder or pro-rated figure — every one is blocked by GD-1 (GOV-04) and named individually in §27 Tier 1. Adds no line-item breakdown (BR-FIN-007, NOT_DECIDED). Adds no payer field (E-14). Does not aggregate across siblings or a family, which has no party model and no rule (GOV-02, GOV-10). **GOV-02 supplied the party model on 2026-08-24 but *not* the rule: §18.7 authorizes no financial surface at all, so cross-sibling aggregation stays forbidden behind GOV-10 and OD-8.**
**15. Risk if implemented incorrectly** An aggregate is the most natural place for an unratified Finance rule to appear. A single overdue column derived from a `due_date` that §15.3 records as typed by hand and never acted on would implement one side of GD-1 without a ruling. Aggregating across a guardian would build family billing, which OD-8 forbids.
**16. Expected token/context scope** **M**

---

### ACT-12 — Bulk atomic attendance save

**1. Act ID** ACT-12
**2. Domain** Attendance (backend + frontend)
**3. Objective** Replace the per-student save loop with one atomic bulk write, so a register is never half-recorded.
**4. Product Truth sections used** §11 A-2, A-6; §23 P-01
**5. Owner decisions required** **None.** A-6 records the current per-student loop as MISSING functionality, honestly disclosed. Atomicity is a data-integrity property, not a business rule.
**6. ADR/governance dependency** **A short engineering authorization is advisable**, because this adds an endpoint shape to a ratified context. It creates no vocabulary — ADR-032 already fixes the actor model and the session anchor, and both are unchanged.
**7. Backend changes** A bulk record endpoint accepting a roster for one session and committing in a single unit of work, beside the existing per-record route in `backend/app/api/v1/attendance.py`. Existing routes stay for compatibility.
**8. Frontend changes** `frontend/src/screens/AttendanceWorkspace.tsx` — one call instead of a loop, with a single success or failure outcome.
**9. Database/migration changes** None.
**10. Permissions required** `attendance.record` — existing, and the same gate as the single-record route. No new code.
**11. Tests required** An all-or-nothing test proving a mid-roster failure leaves zero records written; a happy-path test; a re-save test; a test that Teacher is still refused with 403, protecting A-1; a tenant-isolation test.
**12. Acceptance criteria** A partial failure writes nothing; the actor model is unchanged, with Reception recording and Teacher view-only; attendance stays anchored to sessions; the existing per-record route still works.
**13. Dependencies on previous acts** **ACT-01 must land first.** Retiring the legacy `/attendance` screen removes the second, UUID-labelled surface that would otherwise also need this behaviour.
**14. Explicit non-goals** Does **not** add attendance corrections — rejected vocabulary, OUT_OF_SCOPE under ADR-032. Does not add thresholds or justified-absence handling (A-5, NOT_DECIDED, in the `POLICY_UNDEFINED` register). Does not change who may record.
**15. Risk if implemented incorrectly** A bulk endpoint that permits editing an already-recorded value implements attendance correction under another name, and that vocabulary is explicitly rejected. Non-atomic behaviour behind a bulk-shaped route is worse than the honest loop it replaces.
**16. Expected token/context scope** **M**

---

### Phase 4 summary

| | |
|---|---|
| **What can be implemented now** | All four. ACT-09 and ACT-10 need nothing; ACT-11 and ACT-12 are best preceded by a short engineering authorization confirming they add no business rule to a ratified context. |
| **What is blocked** | Every Finance figure beyond the certified chain — outstanding, aging, overdue, reminders, delinquency, installments, line items — blocked by GD-1 (GOV-04). The Scheduling BC (S-2). Group capacity and demand thresholds (G-2, G-7). Attendance thresholds (A-5). |
| **What must be decided first** | Nothing for ACT-09 and ACT-10. For ACT-11 the boundary is not a decision but a discipline: aggregate only what the certified chain already supports. |

---

## PHASE 5 — UX AND POLISH ON ALREADY-DECIDED CONTRACTS

**READY, with two acts needing their own small authorization.** Nothing here decides anything. Each act implements a UX contract Product Truth already marks DECIDED, or corrects a document.

---

### ACT-13 — Surface the repaired Admission record

**1. Act ID** ACT-13
**2. Domain** Admission / frontend
**3. Objective** Show on the Admission screens what Phase 2 added to the record: the Arabic name, the forward link to the enrollment, and the note history.
**4. Product Truth sections used** §3.3, §7 E-4, §23 P-06, P-07, P-11; §30 safe list items 3, 4, 6, 7, 8 and the caution attached to them
**5. Owner decisions required** **None.** Each field this act displays was authorized by the act that created it.
**6. ADR/governance dependency** None new, and this act is bounded by the §30 caution: it is presentation work on the Admission screens whose *workflow* remains blocked. Displaying a field that exists is hygiene; displaying a state that does not exist is pipeline work.
**7. Backend changes** None. Everything it displays was delivered by ACT-04, ACT-05 and ACT-06.
**8. Frontend changes** `frontend/src/screens/AdmissionForm.tsx` — Arabic name inputs with `dir="rtl" lang="ar"`, following the four existing Student surfaces. `frontend/src/screens/AdmissionDetail.tsx` — Latin primary with Arabic secondary; a forward link to the enrollment where `enrollment_id` is set; the note history from the new read endpoint. `frontend/src/api/client.ts` — the notes list call and the widened Admission types.
**9. Database/migration changes** None.
**10. Permissions required** None new.
**11. Tests required** A test that an Arabic name round-trips through the form; a test that the enrollment link appears only when the reference exists; a test that notes render, and that an empty history shows an honest placeholder rather than a blank; RTL attribute assertions matching the Student precedent.
**12. Acceptance criteria** No auto-translation, which P-07 forbids in terms; Latin remains required and Arabic optional; a request with no enrollment shows no dead link; the note history is read-only, with no edit or delete affordance.
**13. Dependencies on previous acts** **ACT-04, ACT-05 and ACT-06 must all land first.** Also after ACT-02 and ACT-03, which touch the same two screens.
**14. Explicit non-goals** Adds no pipeline state, no status filter beyond the three that exist, no contact-attempt form, no follow-up date field, no recommendation panel and no management-decision control. Every one of those is Phase 6 and blocked by GOV-01.
**15. Risk if implemented incorrectly** This screen is where the blocked workflow is most tempting to approximate. A follow-up date input, or a status dropdown offering `WAITING`, would build the forbidden capability in the one layer nobody thinks of as the domain.
**16. Expected token/context scope** **M**

---

### ACT-14 — Student 360: tabbed, deep-linkable, route-is-state

**1. Act ID** ACT-14
**2. Domain** Student 360 / frontend architecture
**3. Objective** Restructure the 704-line monolith into the tabbed, deep-linkable, lazy-loaded workspace the UX contract already specifies, including the Finance tab.
**4. Product Truth sections used** §14 S360-1…S360-6, §23 P-03, P-04, P-10
**5. Owner decisions required** **None.** S360-2 and S360-3 are DECIDED and not implemented; P-10 is DECIDED and not implemented.
**6. ADR/governance dependency** None. Blueprint V2 §31 binds UX, and this act implements a contract it already carries.
**7. Backend changes** None required. If ACT-11 has landed, the Finance tab consumes that aggregate rather than adding fetches.
**8. Frontend changes** `frontend/src/screens/StudentDetail.tsx` — split into tabs, move the tab into the URL so a deep link restores it, and lazy-load each tab to retire the eight-fetch fan-out. The Finance tab replaces the current per-enrollment contract link column.
**9. Database/migration changes** None.
**10. Permissions required** None new. Each tab must degrade honestly when the principal lacks the relevant permission, showing a placeholder rather than an empty frame or an error.
**11. Tests required** A deep-link test per tab; a test that only the active tab fetches; permission-degradation tests per tab; the existing `StudentDetail.test.tsx` must pass or be extended rather than weakened.
**12. Acceptance criteria** The tab lives in the URL and survives a reload; the initial load issues fewer requests than today; no UUID appears as a primary label, which ACT-02 established and this act must not regress; the Finance tab shows only certified-chain data.
**13. Dependencies on previous acts** After ACT-02, which fixes the attendance block on this screen. After ACT-11 if the Finance tab is to use the aggregate.
**14. Explicit non-goals** Adds no Books section for the student (S360-5, MISSING and unauthorized as a capability); adds no Student Progress surface (AS-4, NOT_DECIDED); adds no finance figure beyond the certified chain; adds no guardian or sibling panel, which is blocked by GOV-02. **GOV-02 landed 2026-08-24, but the non-goal stands: the panel presumes ACT-26's tables, which do not exist yet, and this act runs at 14 — well before 36.**
**15. Risk if implemented incorrectly** A Finance tab is an inviting place to show an outstanding balance or an aging figure, both of which are blocked by GD-1. A guardian panel would presume GOV-02 **— now ratified, so the correct statement is that it presumes ACT-26, which has not shipped.**
**16. Expected token/context scope** **L** — the largest frontend act in the plan.

---

### ACT-15 — Documentation synchronization (docs-only)

**1. Act ID** ACT-15
**2. Domain** Governance hygiene
**3. Objective** Bring the stale governance documents into line with what actually shipped, by appending dated post-act sections.
**4. Product Truth sections used** §25 PT-C5, §26 (documentation currency), §27 safe list item 10, §30 safe list item 10
**5. Owner decisions required** **None.**
**6. ADR/governance dependency** **GOV-12 must authorize it first.**
**7. Backend changes** None.
**8. Frontend changes** None.
**9. Database/migration changes** None.
**10. Permissions required** None.
**11. Tests required** None. Any test referencing a stale figure — for example the 56-permission claim against the live 91 — should be checked, but this act changes documents rather than tests.
**12. Acceptance criteria** The five stale load-bearing claims PT-C5 names are corrected: the permission count, books, the wizard, the schedule UI, and the student finance hub. Corrections are **appended as dated sections**, never rewritten in place, so the record of what was true when each decision was taken survives. `ADR_INDEX.md`, `CHANGELOG.md`, `HANDOFF.md` and `PROJECT_STATUS.yaml` are included in the sweep.
**13. Dependencies on previous acts** Should run **last** among the ready acts, so it captures the outcomes of Phases 1 through 5 in one pass instead of several.
**14. Explicit non-goals** Changes no product position, resolves no conflict, and writes no code. A stale document is corrected, not re-decided.
**15. Risk if implemented incorrectly** Rewriting history in place destroys the audit trail Product Truth depends on. Correcting a document by *changing a decision* rather than recording an outcome would silently resolve a conflict.
**16. Expected token/context scope** **M** — many files, each touched lightly.

---

### ACT-16 — Realistic demo data on the demo tenant

**1. Act ID** ACT-16
**2. Domain** Seed data
**3. Objective** Populate the demo tenant with realistic data so an acceptance gate can be run honestly.
**4. Product Truth sections used** §27 safe list item 11, §30 safe list item 11; the live-data counts throughout §3–§20
**5. Owner decisions required** **None on product substance.**
**6. ADR/governance dependency** **Requires its own DB-write authorization**, which Product Truth states explicitly. This is the only act in the ready set that writes to a database.
**7. Backend changes** `backend/scripts/seed_demo_data.py` — extended coverage. No application code.
**8. Frontend changes** None.
**9. Database/migration changes** **No schema change.** Data only, and confined to the demo tenant.
**10. Permissions required** None new. The seed must respect tenant-by-construction and write `tenant_id` on every row (TI-1).
**11. Tests required** A seed idempotency test; a test that every seeded row carries the demo tenant id; a test that no other tenant is touched.
**12. Acceptance criteria** The demo tenant holds enough data to exercise the shipped workflows end to end — currently 1 contract, 1 invoice, 1 payment, 0 refunds, 0 templates, 0 certificates, and 0 teacher assignments, so most certified paths have been run once or never. No production tenant is touched. The seed is re-runnable.
**13. Dependencies on previous acts** After the ready acts that change the schema — ACT-04 and ACT-05 — so the seed populates the new columns rather than needing a second pass.
**14. Explicit non-goals** Seeds **no** capability that does not exist: no pipeline states, no contact attempts, no placement results, no guardians, no cash movements, no payroll. Seeding a row for a blocked capability would assert the capability exists.
**15. Risk if implemented incorrectly** Writing to a real tenant. Seeding rows for blocked capabilities, which would then be discovered by a later act and mistaken for evidence that the capability shipped.
**16. Expected token/context scope** **M**

---

### Phase 5 summary

| | |
|---|---|
| **What can be implemented now** | ACT-13 and ACT-14 immediately, once their Phase 2 dependencies land. ACT-15 after GOV-12. ACT-16 after a DB-write authorization. |
| **What is blocked** | Books per student (S360-5); Student Progress (AS-4); any Finance figure beyond the certified chain; any guardian or sibling panel. |
| **What must be decided first** | GOV-12 for ACT-15; a DB-write authorization for ACT-16. Neither is a product decision. |

---

## PHASE 6 — ADMISSION DEMAND-MANAGEMENT RESTORATION

~~**BLOCKED — GOV-01.**~~ **UNBLOCKED — GOV-01 ratified 2026-08-24 as ADR-033 §19 (Amendment A1).** This is the largest body of owner-decided product truth in the plan. ~~and none of it may start.~~ §29 OD-1 settled *what the product is*; A1 supplies the engineering authorization, so five of the six acts may now start — ACT-17, ACT-18, ACT-19, ACT-21, ACT-22. **ACT-20 stays blocked** on a demand-threshold specification that no source provides.

The six acts are sequenced here so that when GOV-01 lands the work is ready to start, not so that it can start early. **GOV-01 has now landed.**

**Two constraints govern the whole phase — both now discharged by A1.** ~~The state set must come from GOV-01~~ The state set is **A1 §19.3**: nine states — `NEW`, `WAITING`, `CONTACT_SCHEDULED`, `CONTACTED`, `DEFERRED`, `CONFIRMED`, `DECLINED`, `CANCELLED`, `ENROLLED` — with the exhaustive transition matrix at **§19.4**; `ENROLLED`/`DECLINED`/`CANCELLED` terminal, `WAITING`/`DEFERRED` not, and **no reopen edge**. A1 records these as a **T3 engineering authorization inside the owner's decided intent**, because §29 OD-1 says the owner named workflow *stages* and not a normative enumeration of state codes — so implement A1's list, and do not re-derive one from ADM-000. ~~And whether new permission codes may be created is a GOV-01 output, because R-8 currently puts new vocabulary out of scope.~~ On permissions, **A1 §19.7 authorizes exactly one new code — `admission.decide`** — gating confirm, defer, decline and the management-decision record. **No other code may be created by any act in this phase.** Which *role* holds it is GD-5's ruling, not this phase's, so no role→code seeding follows. **A1 §19.6 is the complete vocabulary list: a term absent from it is still forbidden** (notably `Requeue` — the authorized spelling is `QueueForFollowUp`).

---

### ACT-17 — Admission pipeline states and permanent state history

**1. Act ID** ACT-17
**2. Domain** Admission (domain + persistence)
**3. Objective** Replace the three-state lifecycle with the authorized pipeline, and record every transition permanently.
**4. Product Truth sections used** §3.2, §3.3, §3.4, §5 PR-6, §26 (Admission pipeline), §27 Tier 1, §29 OD-1
**5. Owner decisions required** **Ruled (OD-1).** The demand-management model is product truth; `NEW → ENROLLED` and `NEW → CANCELLED` are explicitly rejected as the model.
**6. ADR/governance dependency** ~~**GOV-01, mandatory.**~~ **GOV-01 SATISFIED — ADR-033 §19 (Amendment A1), 2026-08-24.** The state set implemented must be the set GOV-01 authorizes, not ADM-000 read directly: **A1 §19.3** — `NEW`, `WAITING`, `CONTACT_SCHEDULED`, `CONTACTED`, `DEFERRED`, `CONFIRMED`, `DECLINED`, `CANCELLED`, `ENROLLED`. The legal edges are **A1 §19.4** and that matrix is exhaustive: `ENROLLED`/`DECLINED`/`CANCELLED` are terminal, `WAITING`/`DEFERRED` are not, and there is **no reopen edge** — a returning declined applicant is a new request. Commands: `QueueForFollowUp`, `ScheduleContact`, `RecordContact`, `Confirm`, `Defer`, `Decline`, plus `CancelAdmissionRequest` **widened** to every non-terminal state and `RequestEnrollment` **narrowed** to `CONFIRMED → ENROLLED`. Events: `AdmissionRequestStatusChanged` and the five other `Admission*` names in §19.4. **Placement, recommendation and management decision add no state.**
**7. Backend changes** The `admissionstatus` enum, the entity lifecycle and its guards, transition commands and handlers, a state-history table and repository, and the API routes for each transition.
**8. Frontend changes** Deferred to a later act in this phase. Labels for new states extend the ACT-03 map only after the states exist.
**9. Database/migration changes** Additive migration extending the PostgreSQL `admissionstatus` enum, plus a new state-history table with `tenant_id` NOT NULL from its first migration (TI-1). **Per A1 §19.5:** the table is `admission_request_status_history`, append-only — **no UPDATE and no DELETE path may exist at any layer**. The enum extension needs an alembic `autocommit_block` (PG 12+ forbids `ADD VALUE` inside a transaction); PostgreSQL has no `DROP VALUE`, so the downgrade leaves the six new labels inert and **must not** recreate the type. House precedent: `d3e8b5f1a902` for `enrollmentstatus`.
**10. Permissions required** ~~**Determined by GOV-01.** If new codes are authorized, they are seeded here; if not, transitions reuse `admission.*` and the act must say so.~~ **A1 §19.7:** transitions reuse the existing `admission.*` codes — `admission.create` for reception recording, `admission.cancel`, `admission.enroll`, `admission.view` for reads. The one new code, `admission.decide`, gates confirm/defer/decline; **seed it in ACT-21, not here**, and create no other code.
**11. Tests required** A transition test per legal edge and per rejected edge; a test that history is append-only and never deleted; a test that existing `NEW`, `ENROLLED` and `CANCELLED` rows remain valid; migration and tenant-isolation tests; the existing admission API and application tests must be updated rather than weakened.
**12. Acceptance criteria** Waiting and deferred applicants remain in history (OD-1); history is never silently deleted; every transition records actor and timestamp; no group is created by any transition; no enrollment row is written by Admission.
**13. Dependencies on previous acts** ~~GOV-01.~~ GOV-01 ratified. After ACT-04 and ACT-05, which touch the same entity, mapper and table — both complete.
**14. Explicit non-goals** No contact attempts (ACT-18), no follow-up dates (ACT-19), no recommendation (ACT-20), no management-decision record (ACT-21), no placement gate (Phase 7), no guardian (Phase 8).
**15. Risk if implemented incorrectly** Inventing states GOV-01 did not authorize repeats the exact failure ADR-033 R-6 alleged. A transition that writes an enrollment breaks E-1. A destructive history write breaks the OD-1 invariant that history is never silently deleted.
**16. Expected token/context scope** **L**

---

### ACT-18 — Contact attempts as business history

**1. Act ID** ACT-18
**2. Domain** Admission (domain + persistence)
**3. Objective** Record every contact attempt with date, user, result and notes, as first-class business history.
**4. Product Truth sections used** §3.2 stage 6, §3.4, §26 (contact / follow-up history), §27 Tier 1, §29 OD-1
**5. Owner decisions required** **Ruled (OD-1).** Contact attempts are business history.
**6. ADR/governance dependency** ~~**GOV-01, mandatory** — ADR-033 §11 currently refuses `admission_contact_attempts` by name, and §13 forbids the `ScheduleContact` and `RecordContact` commands.~~ **GOV-01 SATISFIED — A1 §19.5 withdraws the §11 refusal of `admission_contact_attempts` on that one point, and §19.6 releases `ScheduleContact` and `RecordContact`.** The rest of §11 stands: additive only, no drops, `tenant_id` NOT NULL, single alembic head.
**7. Backend changes** A contact-attempt entity, table, repository, commands, handlers and routes. BR-105 and BR-109 define the field set; no field beyond them may be invented. **A1 §19.5 reaffirms this as a hard boundary.**
**8. Frontend changes** Deferred.
**9. Database/migration changes** A new `admission_contact_attempts` table, `tenant_id` NOT NULL from its first migration.
**10. Permissions required** ~~Per GOV-01.~~ **A1 §19.7:** `admission.view` to read attempts, `admission.create` to record one. **No new code here** — `admission.decide` does not gate contact recording.
**11. Tests required** Create and list tests; an append-only test; tenant-isolation and migration tests; a test that an attempt is never silently deleted.
**12. Acceptance criteria** Each attempt records date, user, result and notes; history is append-only; the shape follows BR-105/109 exactly.
**13. Dependencies on previous acts** GOV-01, then ACT-17 — an attempt is recorded against a pipeline state. Also after ACT-06, so the read-only note surface exists first and is not confused with this one.
**14. Explicit non-goals** A contact attempt is **not** an admission note and must not replace or absorb it. Notes stay free text; attempts are structured history. No notification, no reminder, no task — those are Operations Center and blocked by GOV-07.
**15. Risk if implemented incorrectly** Merging notes and attempts destroys the distinction the sources draw. Emitting a reminder builds a fragment of the blocked Operations Center.
**16. Expected token/context scope** **L**

---

### ACT-19 — Follow-up dates and the reception follow-up queue

**1. Act ID** ACT-19
**2. Domain** Admission + Reception workspace
**3. Objective** Make the next follow-up date first-class workflow data, and turn the reception cockpit's "call these parents today" panel into a real query over it.
**4. Product Truth sections used** §3.2 stage 6, §3.5, §26 (contact / follow-up history), §27 Tier 1, §29 OD-1
**5. Owner decisions required** **Ruled (OD-1).** Follow-up dates are first-class workflow data.
**6. ADR/governance dependency** ~~**GOV-01, mandatory.**~~ **GOV-01 SATISFIED — A1 §19.5 settles this act's open question.**
**7. Backend changes** ~~A follow-up date on the contact attempt or the request as GOV-01 directs, plus a due-today query endpoint.~~ **A1 §19.5 rules it both ways, deliberately: the contact attempt is the source of truth, and `admission_requests.next_follow_up_date` is a stored projection of the latest attempt** — so the reception cockpit queries one indexed column instead of aggregating per request (the same principle that motivated ACT-09/ACT-10). Plus a due-today query endpoint.
**8. Frontend changes** `frontend/src/screens/ReceptionToday.tsx` — replace the current filter, which selects `status` and a `created_at` of today, with a query on the follow-up date.
**9. Database/migration changes** Additive column, nullable — `admission_requests.next_follow_up_date`, plus the follow-up index A1 §19.5 authorizes. **Nothing else.**
**10. Permissions required** ~~`admission.view`, or as GOV-01 directs.~~ **`admission.view`** — A1 §19.7 creates no code for reads.
**11. Tests required** A due-today query test; a test for a request with no follow-up date; timezone-boundary tests, since "today" is a business-day judgment; tenant isolation. **Plus a test that the projection matches the latest attempt**, since A1 makes the attempt authoritative.
**12. Acceptance criteria** The reception panel answers the question it claims to answer; a request with no follow-up date is absent rather than defaulted into the queue; the date is queryable rather than derived.
**13. Dependencies on previous acts** ~~GOV-01,~~ GOV-01 ratified; ACT-17, ACT-18.
**14. Explicit non-goals** No automatic reminder, notification, escalation or overdue state — all Operations Center, blocked by GOV-07. No auto-defer: §29 OD-1 records the 90-day registration expiration named in PR-7 as having no parameters, so it stays NOT_DECIDED.
**15. Risk if implemented incorrectly** An overdue or escalation state is the Operations Center arriving through the back door. Auto-deferring on a 90-day rule invents parameters no source defines.
**16. Expected token/context scope** **M**

---

### ACT-20 — Demand aggregation and group recommendation

**1. Act ID** ACT-20
**2. Domain** Admission (read model)
**3. Objective** Aggregate open demand by program and level and surface a recommendation, without ever creating a group.
**4. Product Truth sections used** §3.2 stage 4, §8.2 G-1, G-3, G-6; §26 (demand recommendation); §27 Tier 2; §29 OD-1
**5. Owner decisions required** **Ruled on the principle (OD-1)** — the system recommends and never creates a group automatically. **The demand threshold is NOT_DECIDED** (§8.2 G-2: T1 188,940 states the principle, no threshold parameter exists).
**6. ADR/governance dependency** ~~**GOV-01, mandatory** — ADR-033 §13 currently forbids `RecommendationGenerated`.~~ **GOV-01 SATISFIED** — A1 §19.6 releases `RecommendationGenerated` (authorized event spelling: `AdmissionDemandRecommendationGenerated`) and the five recommendation terms. **A1 §19.5 also rules this a read model with no recommendation table.** **STILL BLOCKED: a threshold specification is required**; without it the recommendation has no trigger and this act cannot complete. **This is now the only thing blocking the act.**
**7. Backend changes** A read model aggregating open requests by program and level, and a recommendation surface using the vocabulary `ADMISSION_PIPELINE.md` records — open_group, urgent, insufficient, merge, growth_trend. **No table** (A1 §19.5).
**8. Frontend changes** A read-only recommendation view. No create-group control.
**9. Database/migration changes** None expected; the aggregate reads existing rows. **A1 §19.5 makes this binding, not an expectation: no recommendation table may be created.**
**10. Permissions required** ~~Per GOV-01.~~ **`admission.view`** — A1 §19.7 creates no code for reads. Deciding on a recommendation is ACT-21's `admission.decide`.
**11. Tests required** Aggregation tests; **a test asserting no group is created by any path in this act**, protecting G-1 and G-3; tenant isolation; a test that the recommendation is advisory and carries no side effect.
**12. Acceptance criteria** The system recommends and never decides; no group is created anywhere in this act; the threshold used is the one a governance act specified and is not hard-coded from a guess.
**13. Dependencies on previous acts** GOV-01, ACT-17. Blocked additionally by the missing threshold.
**14. Explicit non-goals** Creates no group, under any condition. Adds no capacity model (G-7, NOT_DECIDED). Adds no split or merge execution — G-6 is CONFLICT under PT-C2 and CR-A4, so a merge or split may be *recommended* but never performed. Adds no work item, which is GOV-07.
**15. Risk if implemented incorrectly** Auto-creating a group violates the most emphatic invariant in the entire Product Truth, stated in the primary source, in ADM-000, in §8.2 and again in OD-1. Hard-coding a threshold invents the NOT_DECIDED rule.
**16. Expected token/context scope** **M**

---

### ACT-21 — Management decision record

**1. Act ID** ACT-21
**2. Domain** Admission (domain + persistence)
**3. Objective** Record the management decision taken against a recommendation — open group, delay, reject, merge demand, open multiple, split — as a durable business record.
**4. Product Truth sections used** §3.2 stage 5, §26 (management decision), §27 Tier 2, §29 OD-1
**5. Owner decisions required** **Ruled (OD-1)** — the decision always belongs to management.
**6. ADR/governance dependency** ~~**GOV-01, mandatory** — the §13 vocabulary freeze covers these terms.~~ **GOV-01 SATISFIED** — A1 §19.6 releases the decision terms and adds `admission_management_decisions`, `AdmissionManagementDecisionRecorded`, and the decision vocabulary `open_group` / `urgent` / `insufficient` / `merge` / `growth_trend`.
**7. Backend changes** A decision entity or event, its table, a command and handler, and a route. **Table name is fixed by A1 §19.5: `admission_management_decisions`.**
**8. Frontend changes** A decision control for the authorized role, and the decision history on the request.
**9. Database/migration changes** A new table, `tenant_id` NOT NULL from its first migration.
**10. Permissions required** ~~Per GOV-01. This is the most likely place a genuinely new code is needed, since deciding is not creating.~~ **`admission.decide` — the one new code A1 §19.7 authorizes, seeded by this act.** It gates the confirm/defer/decline transitions *and* the management-decision record. **No other new code may be created.** A1 §19.7 explicitly does **not** say which role holds it — that is GD-5 — so seed the code without assigning it to a role.
**11. Tests required** A test that recording a decision creates no group; a test that the decision is durable and attributed; an authorization test that a principal without the gate is refused; tenant isolation. **Plus a test that a principal holding only `admission.create` cannot decline a request** — the concrete case A1 §19.7 gives for why the code exists at all.
**12. Acceptance criteria** The decision is recorded with actor, timestamp and the recommendation it responds to; recording a decision has no automatic side effect on groups or enrollments; history is preserved.
**13. Dependencies on previous acts** ~~GOV-01, ACT-17, ACT-20.~~ GOV-01 ratified; ACT-17. **The ACT-20 dependency is severed by A1 §19.5:** the recommendation is a read model with no table, so the decision record references a recommendation *computed at read time* and does not wait on ACT-20's blocked threshold. Where field 12 says "the recommendation it responds to", record the decision's own inputs, not a foreign key into a table that will never exist.
**14. Explicit non-goals** Executes nothing. A decision to open a group does not open one — group creation stays a separate, human, Group-BC action. No approval queue, which is GOV-07.
**15. Risk if implemented incorrectly** Wiring the decision to an automatic group creation collapses the recommend-decide separation that is the core of the owner-decided model.
**16. Expected token/context scope** **M**

---

### ACT-22 — Correct the enrollment handoff ordering

**1. Act ID** ACT-22
**2. Domain** Admission / Enrollment boundary
**3. Objective** Restore the documented direction — Admission *requests* and the Enrollment BC *creates* — replacing the shipped intake that requires the enrollment to already exist.
**4. Product Truth sections used** §7 E-1, E-3; §26 (enrollment handoff); §29 OD-1; §30 item 7
**5. Owner decisions required** **Ruled (OD-1).** Admission requests enrollment; Admission does not own enrollment persistence.
**6. ADR/governance dependency** ~~**GOV-01**, because the request step is part of the pipeline whose commands are frozen.~~ **GOV-01 SATISFIED** — A1 §19.4 **narrows `RequestEnrollment` to the single edge `CONFIRMED → ENROLLED`**, which is precisely the ordering this act restores. ADR-033 §8 already fixes the ownership direction and does not need amending — only the ordering changes; **A1 §19.8 reaffirms §4 and §8 unamended.**
**7. Backend changes** An enrollment-request command in Admission that asks the Enrollment BC to create, most likely through the existing in-memory event publisher, plus the corresponding Enrollment-side subscriber. Admission still writes nothing to enrollment tables.
**8. Frontend changes** The confirmation flow no longer requires an operator to create the enrollment first.
**9. Database/migration changes** None expected — ACT-05 already added the traceability reference.
**10. Permissions required** `admission.enroll` and `enrollments.create`, both existing.
**11. Tests required** A test that Admission writes nothing to enrollment persistence, protecting E-1; an end-to-end test of the corrected ordering; a failure test proving a failed enrollment creation leaves the admission request in a coherent state; tenant isolation.
**12. Acceptance criteria** The ordering matches the documented direction; Admission imports nothing from the Enrollment write side; the `enrollment_id` reference from ACT-05 is populated by the new path; the previous intake either still works or is retired deliberately with the change recorded.
**13. Dependencies on previous acts** ~~GOV-01,~~ GOV-01 ratified; ACT-05, ACT-17.
**14. Explicit non-goals** Does not move enrollment ownership into Admission — E-1 is the most consistently honoured boundary in the product. Does not create groups, which is E-5 and belongs to Enrollment. Does not create a financial contract: F-10 requires that Admission never owns Finance, and Study-Contract auto-creation is NOT_DECIDED (BR-FIN-008/034).
**15. Risk if implemented incorrectly** Creating the enrollment row inside Admission would break E-1 and would be the single most damaging boundary violation available in this plan. Triggering contract creation from the handoff would import a NOT_DECIDED Finance rule.
**16. Expected token/context scope** **L**

---

### Phase 6 summary

| | |
|---|---|
| **What can be implemented now** | ~~**Nothing.** All six acts are blocked.~~ **Five of six, since GOV-01 was ratified on 2026-08-24:** ACT-17 (nine states + append-only status history), ACT-18 (contact attempts), ACT-19 (follow-up date + due-today queue), ACT-21 (management decision + `admission.decide`), ACT-22 (handoff ordering). Run them in that order — each builds on ACT-17's state machine. |
| **What is blocked** | ~~The entire Admission workflow: pipeline states, state history, contact attempts, follow-up dates and queue, demand aggregation, recommendation, management decision, and the handoff ordering correction.~~ **ACT-20 only** — demand aggregation and the recommendation surface. A1 §19.5 additionally rules that when it does run, it is a **read model with no recommendation table**. |
| **What must be decided first** | ~~**GOV-01** for all six.~~ **Nothing for the five ready acts.** A1 fixes the state set (§19.3–§19.4 — implement that list, not ADM-000 read directly), the persistence (§19.5), the vocabulary (§19.6 — complete list) and the permissions (§19.7 — exactly one new code, `admission.decide`, and no other). **ACT-20 still needs a demand-threshold specification that no source provides** (G-2, NOT_DECIDED). |

---

## PHASE 7 — PLACEMENT TESTING

~~**BLOCKED — GOV-03.**~~ **UNBLOCKED — GOV-03 ratified 2026-08-24 as ADR-033 §20 (Amendment A2).** Placement was owner-decided as a requirement (OD-2) and may not be dropped from Product Truth; OD-2 then left the ownership question "explicitly to architecture", and A2 takes it as a T3 decision.

**The ruling all three acts must be read against.** Program declares *whether*: one released column, `programs.requires_placement_test BOOLEAN NOT NULL DEFAULT false`, on `programs` — **not** on `curricula`, `levels` or `scopes`. **Admission owns the test, the result, the recommended level, the override and the BR-005 gate**, in three additive tables: `admission_placement_tests` (new PG enum `placementteststatus` — `SCHEDULED` / `COMPLETED` / `CANCELLED`; also records `requires_flag_at_scheduling`, the flag value actually used), `admission_placement_results` (`uq_placement_result_per_test`, free-text `raw_outcome`, `recommended_level_id`), and `admission_placement_level_overrides` (**append-only — no UPDATE and no DELETE path at any layer**). **Assessment owns nothing** placement-related; **Enrollment is untouched**. There is **no `Placement` bounded context**.

**Three constraints that bind every act in this phase.**

1. **The recommended level is recorded, never derived** (A2 §20.6). No scoring band, threshold constant, mapping table, mapping function or default may be written. This is what makes ACT-24 buildable without the mapping specification no source provides — the act's own field 6 drew exactly this line.
2. **The gate is a guard on the existing `Confirm` command, not a state and not an edge** (A2 §20.7). **Amendment A1 is untouched: the §19.4 transition matrix stays exhaustive and gains nothing.** The guard is evaluated at confirmation time, satisfied only by a `COMPLETED` test with a result, never auto-creating one, and fails as `INVALID_STATE` → 422.
3. **Zero new permission codes** (A2 §20.9). `programs.update` for the flag, `admission.view` to read, `admission.create` to schedule and record, and A1's already-authorized `admission.decide` to override and to confirm. **A2 §20.8 is the complete vocabulary list: a placement term absent from it is still forbidden** — notably `PlacementPolicy`, `assessment_type`, `PLACEMENT`, `retake`, and every score/band/grade/mapping name.

~~Today nothing exists. The only backend token is `WAITING_PLACEMENT`, an Enrollment-BC status that no code path can set or clear; the only frontend hit was `replacement` in `LessonView.tsx`, a false positive.~~

Today nothing exists. **Correction to the struck line (A2 §20.7):** `WAITING_PLACEMENT` is **not** unreachable — it is a ratified ADR-029 §6.3 initial state that `POST /enrollments` accepts (`backend/app/api/v1/enrollments.py:108`) and that clears to `ACTIVE`, `WAITING_PAYMENT` or `CANCELLED`. What it lacks is a placement **record** behind it. A2 leaves it exactly as ADR-029 ratified it and **does not authorize wiring it**; who moves an enrollment out of it, and when, is listed undecided at §20.10. The frontend hit `replacement` in `LessonView.tsx` was and remains a false positive.

**Still undecided after A2, each needing its own act (§20.10):** retake semantics · scoring · placement for an already-enrolled student (**it does not inherit Admission's ownership**) · who clears `WAITING_PLACEMENT` · whether an override may itself be overridden · notifications · per-level flags. The 500 DA placement fee stays blocked behind **CR-A6 / GOV-09**, and no authorized placement table carries a fee, price or amount column.

---

### ACT-23 — `requires_placement_test` on Program

**1. Act ID** ACT-23
**2. Domain** Program ~~, or the context GOV-03 names~~ — **ruled: Program** (A2 §20.2)
**3. Objective** Let a Program declare that it requires a placement test.
**4. Product Truth sections used** §6.1, §6.2, §6.3, §26 (placement test), §27 Tier 2, §29 OD-2
**5. Owner decisions required** **Ruled (OD-2)** — a Program may require a placement test. ~~Ownership is not ruled.~~ **Ownership ruled 2026-08-24 (A2 §20.2): the flag is Program's.**
**6. ADR/governance dependency** ~~**GOV-03, mandatory.** If Assessment is named, the ADR-034 type freeze must have been addressed there, since a placement test is not one of the frozen types.~~ **SATISFIED — ADR-033 §20 (Amendment A2), 2026-08-24.** Assessment was **not** named, so no ADR-034 interaction arises for this act. The authority for the column is **ADR-031 §9 as narrowed by A2 §20.8** — exactly one released column, and `PlacementPolicy` stays forbidden. **ADR-044 §6 is narrowed identically**, so the flag does **not** join ADR-044's configuration surface.
**7. Backend changes** ~~A boolean on Program or on a placement policy, per GOV-03~~ **`requires_placement_test` on the `Program` aggregate**, through the usual entity, mapper, DTO, schema and API layers. **No policy object** — A2 §20.2/§20.8: a flag declares *whether*, and deciding *how* is Admission's.
**8. Frontend changes** The flag on the program form and its display; deferred until the backend lands.
**9. Database/migration changes** Additive column on `programs`: `BOOLEAN NOT NULL DEFAULT false`, so the 42 active levels across five programs are unaffected. **Not on `levels`, `curricula` or `scopes`** (A2 §20.6). Additive-only per ADR-028; `alembic heads` must remain single.
**10. Permissions required** `programs.update` ~~if Program owns it; otherwise per GOV-03~~ — **confirmed by A2 §20.9**, plus `programs.view` to read. **Zero new permission codes.**
**11. Tests required** Domain, application, API and migration tests; a test that existing programs default to not requiring a test.
**12. Acceptance criteria** The flag is settable and readable; no existing program changes behaviour; the flag alone gates nothing yet, since the gate is ACT-25.
**13. Dependencies on previous acts** ~~GOV-03.~~ **None — GOV-03 ratified 2026-08-24.**
**14. Explicit non-goals** No test entity, no result, no gate, no fee. The 500 DA placement fee is CR-A6 and blocked by GOV-09. **No `PlacementPolicy`. No per-level or per-curriculum flag** — A2 §20.10 leaves per-level variation undecided and assigns it to a future ADR-031/ADR-044 act, not to this one.
**15. Risk if implemented incorrectly** Defaulting to true would gate every existing program and halt admissions. **A2 §20.6 records this as the reason for the `false` default.**
**16. Expected token/context scope** **M**

---

### ACT-24 — Placement test, result and recommended level

**1. Act ID** ACT-24
**2. Domain** ~~The context GOV-03 names~~ **Admission** (A2 §20.2)
**3. Objective** Record that a placement test was taken, its result, and the recommended level it yields.
**4. Product Truth sections used** §6.1, §6.3, §26, §27 Tier 2, §29 OD-2
**5. Owner decisions required** **Ruled (OD-2)** — placement produces a result and a recommended level, and management may override it. **Scoring bands and the result-to-level mapping are NOT_DECIDED** — no source defines them, and this act may not invent them. **A2 §20.6 removes the blocker by removing the need: the recommended level is recorded, never derived.**
**6. ADR/governance dependency** ~~**GOV-03, mandatory.** A mapping specification is additionally required before the recommendation can be produced rather than merely recorded.~~ **SATISFIED — ADR-033 §20 (Amendment A2), 2026-08-24.** The mapping specification is **no longer required**, because A2 §20.6 rules the recommendation *recorded* rather than *produced* — this act's own distinction, adopted verbatim. Vocabulary authority: **A2 §20.8** (complete list). ADR-034 §13 is narrowed to the Assessment BC, which is why the `admission_placement_*` prefix matters.
**7. Backend changes** In the **Admission** BC: a `PlacementTest` aggregate with `PlacementResult` and the append-only `PlacementLevelOverride`; commands `SchedulePlacementTest`, `RecordPlacementResult`, `OverridePlacementLevel`; events `PlacementTestScheduled`, `PlacementTestCompleted`, `PlacementLevelOverridden`; handlers, tenant-scoped repositories with ID-008A ownership probes, DTOs, schemas and routes. `Result[T, Failure]` with the house error map. `version` never exposed at the API boundary. **The applicant is reached through `admission_request_id` and never copied** — R-4's capture-only rule stands, so no applicant name, phone or guardian field appears on any placement table.
**8. Frontend changes** A recording surface and a result display. **No score, band or grade input** — `raw_outcome` is free text and `recommended_level_id` is a level picker.
**9. Database/migration changes** Three new tables — `admission_placement_tests`, `admission_placement_results`, `admission_placement_level_overrides` — `tenant_id` NOT NULL from their first migration, additive only, no drops and no renames, `alembic heads` single. New PG enum `placementteststatus` (`SCHEDULED`/`COMPLETED`/`CANCELLED`) **created** by `sa.Enum(...).create()` and dropped on downgrade: this is *not* the `ALTER TYPE … ADD VALUE` case, so **no `autocommit_block` is needed** and A1's no-`DROP VALUE` caution does not apply. `PgEnum(..., create_type=False)` in the core table. `uq_placement_result_per_test` created by the PG migration and inline for the sqlite test schema (BCMP-006/007 precedent). Indexes: `(tenant_id, admission_request_id)`, `(tenant_id, placement_test_id)`, `(tenant_id, placement_result_id)`. Column shapes are fixed by **A2 §20.6** and may not be extended.
**10. Permissions required** ~~Per GOV-03.~~ `admission.create` to schedule and to record; `admission.view` to read; `admission.decide` (already authorized by A1 §19.7, seeded in ACT-21) to override. **Zero new codes** (A2 §20.9).
**11. Tests required** Recording and retrieval tests; **a test that recording a result mutates no enrollment**, protecting the OD-2 invariant; an override test proving management can override the recommendation **and that the recommendation row is unchanged by it**; a test that no UPDATE or DELETE path exists on the override table; tenant isolation (403 cross-tenant / 404 missing) and migration tests.
**12. Acceptance criteria** A result never automatically mutates enrollment; the recommended level is advisory; an override is recorded rather than silently replacing the recommendation. **Additionally: no derivation logic exists anywhere in the diff** — no band table, no threshold constant, no mapping function, no default level.
**13. Dependencies on previous acts** ~~GOV-03,~~ **ACT-23** (the flag is recorded as `requires_flag_at_scheduling`). GOV-03 ratified 2026-08-24.
**14. Explicit non-goals** No re-evaluation on contest — OD-2 permits it **only** if a detailed policy is specified later, and none exists; **`retake` stays forbidden vocabulary** (A2 §20.8/§20.10). No fee, price or amount column. No automatic enrollment or group change. No new assessment *type*, which ADR-034 freezes — **and no Assessment-BC artifact of any kind**. No placement for an already-enrolled student: A2 §20.10 states that capability does **not** inherit Admission's ownership.
**15. Risk if implemented incorrectly** Auto-applying a recommended level to an enrollment breaks an explicit OD-2 invariant. Inventing scoring bands invents the business rule this plan is forbidden to create. **Rewriting `recommended_level_id` on override, or giving the override table an UPDATE/DELETE path, destroys the audit trail OD-2's "management may override" presumes.**
**16. Expected token/context scope** **L**

---

### ACT-25 — Placement gate on admission approval

**1. Act ID** ACT-25
**2. Domain** Admission ~~+ the placement owner~~ — **Admission owns both sides** (A2 §20.2); Program is consulted for the flag only
**3. Objective** Where a Program requires placement, block admission approval and enrollment progression until placement is complete.
**4. Product Truth sections used** §6.1 (BR-005), §6.3, §26, §27 Tier 2, §29 OD-2
**5. Owner decisions required** **Ruled (OD-2).**
**6. ADR/governance dependency** ~~**GOV-03 and GOV-01, both.** The gate sits on the approval transition, which is a pipeline state that does not exist until GOV-01.~~ **BOTH SATISFIED — A1 (2026-08-24, GOV-01) created `Confirm` and the `CONFIRMED` state; A2 §20.7 (2026-08-24, GOV-03) rules the gate a *guard on that existing command*, not a new state and not a new edge. A1's §19.4 matrix is therefore untouched and stays exhaustive.**
**7. Backend changes** A precondition on the existing `Confirm` command: it fires only when the request's Program has `requires_placement_test = true` **at the moment of confirmation** (A2 §20.5 rule 2, and the value used is what ACT-24 recorded as `requires_flag_at_scheduling`); it is satisfied only by a `COMPLETED` placement test **with a result** — `SCHEDULED` and `CANCELLED` do not satisfy it; failure is a `Result` failure with code `INVALID_STATE` → **422**, carrying enough detail for the UI to name the missing placement. The Program flag is read **through a Program-side query, never a direct table read**.
**8. Frontend changes** An honest explanation of why approval is unavailable, naming the missing placement.
**9. Database/migration changes** None. **No new status label, no enum change, no column** — the guard is behavioural.
**10. Permissions required** Existing — `admission.decide` (A1 §19.7) to confirm, `programs.view` to read the flag. **Zero new codes.**
**11. Tests required** A gate test for a program that requires placement; a pass-through test for one that does not; a test that the gate blocks rather than auto-creates a placement record; a test that a `SCHEDULED`-only test does **not** satisfy the gate; a test that the §19.4 transition matrix is unchanged; tenant isolation.
**12. Acceptance criteria** Approval is blocked only where the Program requires placement; the block is explained in the UI; the gate reads placement state across the boundary cleanly. **Additionally: no state and no edge is added to the A1 §19.4 matrix, and no enrollment row is read or written.**
**13. Dependencies on previous acts** ~~GOV-01, GOV-03,~~ **ACT-17, ACT-23, ACT-24.** Both governance acts ratified 2026-08-24.
**14. Explicit non-goals** Does not auto-create a placement record to satisfy its own gate. Does not block anything for programs that do not require placement. ~~Does not set or clear the orphaned `WAITING_PLACEMENT` Enrollment status without GOV-03 explicitly saying so — that token belongs to a different context and no code path can currently touch it.~~ **Does not set or clear `WAITING_PLACEMENT`. A2 §20.7 declines the permission this line invited it to grant**, and corrects the struck claim: `WAITING_PLACEMENT` is a ratified ADR-029 §6.3 initial state that `POST /enrollments` can set (`backend/app/api/v1/enrollments.py:108`) and that clears to `ACTIVE`/`WAITING_PAYMENT`/`CANCELLED` — it is reachable, merely unbacked by a placement record. Who moves an enrollment out of it, and when, is undecided (§20.10). **E-1 stands in full: this act writes no enrollment persistence.**
**15. Risk if implemented incorrectly** A gate that reads another context's tables directly breaks the boundary discipline that is the healthiest property of this codebase. A gate applied to every program halts admissions. **A gate implemented as a new pipeline state would break A1's exhaustive matrix, which A2 §20.7 exists to prevent.**
**16. Expected token/context scope** **M**

---

### Phase 7 summary

| | |
|---|---|
| **What can be implemented now** | ~~**Nothing.**~~ **All three — ACT-23, ACT-24, ACT-25** — since GOV-03 was ratified on 2026-08-24 as ADR-033 §20 (Amendment A2). In order: the Program flag, then the Admission test/result/override, then the guard on `Confirm`. ACT-25 also needs ACT-17 (which A1 unblocked). |
| **What is blocked** | ~~All placement work, in every bounded context.~~ **The seven items A2 §20.10 leaves undecided** — retake semantics, scoring/bands/mappings, placement for an already-enrolled student, who clears `WAITING_PLACEMENT`, whether an override may itself be overridden, notifications, and per-level flags — **plus the 500 DA placement fee** (CR-A6 / GOV-09) and **any Assessment-BC placement artifact**, which A2 §20.3 rules out structurally. |
| **What must be decided first** | ~~**GOV-03** — ownership of test, result and policy. Then, for ACT-24, a scoring and level-mapping specification that no source provides. ACT-25 additionally needs **GOV-01**, since the approval transition it guards does not exist yet.~~ **Nothing any more.** GOV-03 named the owners; the scoring specification is **no longer required**, because A2 §20.6 rules the recommended level *recorded* rather than *derived*; and GOV-01 landed the same day, so the transition ACT-25 guards exists. The placement fee stays blocked behind **GOV-09**. |

---

## PHASE 8 — PARTY MODEL: GUARDIAN TO 1..N STUDENTS

**READY — GOV-02 ratified 2026-08-24 as ADR-037 §18 (AMENDMENT A1).** ~~**BLOCKED — GOV-02.** The relationship is owner-decided (OD-3) and no context owns it. §27 Tier 2 forbids a `guardians` table, a guardian entity, guardian search or reuse, sibling derivation, and family grouping until a context is named.~~ A context is now named: **the Students BC owns guardian identity.** §27 Tier 2 CR-A3/CR-5 is released for exactly the shape ADR-037 §18.5 authorizes — a `guardians` table, a `student_guardians` link table with `relationship` ∈ {`FATHER`, `MOTHER`, `OTHER`}, one new PG enum `guardianrelationship`, and a nullable identity-only `admission_requests.guardian_id`. **Nothing beyond that list is released**, and §18.8's forbidden table still binds: no `parent_id`/`family_id` on `students`, no `persons`/`parties`, no `Sibling` entity, no `household`/`family_account`, no `guardian_portal`.

**OD-8 governs this phase absolutely.** A structural relationship between people carries **no** financial consequence until a financial rule is written. Whatever ships here ships without a payer field, without a family invoice, and without a discount hook. **Unchanged by Amendment A1** — §18.7 discharges §16.2 **blocker 1 only**; blockers 2, 3 and 4 stand, so family billing remains NOT_DECIDED and the sibling discount and payer model stay blocked behind GOV-10.

---

### ACT-26 — Guardian identity and the guardian-student link — **UNBLOCKED 2026-08-24 (GOV-02 / ADR-037 §18)**

**1. Act ID** ACT-26
**2. Domain** ~~The context GOV-02 names — a Guardian BC, or the Student BC~~ **NAMED: the Students BC.** ADR-037 §18.2 ruled option (b). Not a new bounded context — §18.3 refuses one on the same ground ADR-033 §20.4 refused a Placement BC: the `information_schema` probe for `%guardian%`, `%person%`, `%parent%`, `%family%` returns zero, so there is no surface to discover.
**3. Objective** Give the guardian an identity and express Guardian to 1..N Students, and Student to 1..N Guardians.
**4. Product Truth sections used** §4.1, §4.2, §4.3, §16.2, §26 (guardian rows), §27 Tier 2, §29 OD-3 and OD-8
**5. Owner decisions required** **Ruled (OD-3)** — the relationship is real, both directions are preserved, and siblings are derived rather than modelled. **The owning context is now ruled too (GOV-02, a T3 decision on T3 authority): no further owner involvement is required to start this act.**
**6. ADR/governance dependency** ~~**GOV-02, mandatory**, which amends either ADR-033 R-4 or ADR-037 R-9 depending on the context chosen.~~ **SATISFIED — GOV-02 landed 2026-08-24 as ADR-037 §18 (Amendment A1). Exactly one ADR was amended: ADR-037 at R-9, narrowed not lifted. ADR-033 R-4 stands verbatim.** The implementing session must read §18.5 (authorized persistence), §18.8 (released and still-forbidden vocabulary) and §18.10 (the nine items A1 does *not* decide — "silence here is not permission") before writing anything.
**7. Backend changes** A guardian entity, table, repository and API in the named context, plus a link table carrying the relationship kind — father, mother, other. **PINNED by §18.5:** `guardians` (`id`, `tenant_id`, `school_id`, `full_name` 150, `full_name_ar` 150 nullable, `phone` 30 nullable, `version`, timestamps — **no `email`**, R-9 names it) and `student_guardians` (`id`, `tenant_id`, `student_id`, `guardian_id`, `relationship`, `version`, timestamps, `created_by` nullable). Commands: `RegisterGuardian`, `UpdateGuardian`, `LinkGuardianToStudent`, `UnlinkGuardianFromStudent`. Events: the four `Guardian*` events in §18.8, with **zero subscribers**.
**8. Frontend changes** Guardian capture and, where GOV-02 permits, guardian search and reuse at registration. **§18.10 item 1:** guardian search is a read that **may legitimately return several rows** — reuse is **operator-selected**. No automatic matching, no dedup rule, no merge UI.
**9. Database/migration changes** New tables, `tenant_id` NOT NULL from their first migration. **A link table, never a `parent_id` column** — a column cannot express either direction and was explicitly rejected in the primary source. **§18.5/§18.6 pin the rest:** `UNIQUE(tenant_id, student_id, guardian_id)` = `uq_student_guardian_pair`; three **non-unique** indexes `(tenant_id, student_id)`, `(tenant_id, guardian_id)`, `(tenant_id, phone)`; **no unique constraint on `guardians`** — two guardians may share a name and a phone. `guardianrelationship` is a **new** PG enum, so `sa.Enum(...).create()` / drop on downgrade and **no `autocommit_block`** — do not copy the `enrollmentstatus` mechanics. `students.guardian_name`/`guardian_phone` are **retained, unchanged, not deprecated, and never synchronised by code in either direction**. `down_revision` = the single head current at implementation.
**10. Permissions required** ~~Per GOV-02.~~ **ZERO NEW CODES (§18.9).** `students.view` gates read/list/search, `students.create` gates register, `students.update` gates edit, link **and unlink** — unlink is an update to the student's guardian set, deliberately not a delete code. No `guardians.*` code may be introduced.
**11. Tests required** Both cardinalities; a sibling-derivation query test; **a test asserting no payer, invoice or discount field exists on any guardian artifact**, which is the OD-8 guard; tenant isolation and migration tests. **The OD-8 absence test is mandatory and is the enforcement mechanism §18.7 names** — it must cover `payer_id`, `is_payer`, `payer_type`, `billing_*`, `account_*`, `balance`, `discount_*`, `family_id`, `household`. Add an absence test for `email` on `guardians` and for `parent_id`/`guardian_id`/`family_id` on `students`.
**12. Acceptance criteria** A guardian may hold many students and a student many guardians; siblings are derived from the shared guardian and no Sibling entity exists; the existing free-text `guardian_name` and `guardian_phone` on `admission_requests` are either migrated deliberately or left untouched with the reason recorded; no financial field ships. **DISCHARGED by §18.6: they are left untouched, and the reason is recorded there** — history is never rewritten and no code synchronises the two representations. `alembic heads` must remain single.
**13. Dependencies on previous acts** GOV-02 **(landed)**. After ACT-04, which touches the Admission table this may later relate to.
**14. Explicit non-goals** No sibling entity — OD-3 forbids it. No sibling discount (GD-12, GOV-10). No family billing, which §16.2 forbids prototyping in terms. No payer field (E-14). No parent portal (R-9, OUT_OF_SCOPE for V1). **Plus the nine items of §18.10:** no dedup or merge, no guardian deletion, no rule that a student *must* have a guardian, no primary/emergency-contact flag, no guardian-as-payer, no family billing or sibling discount, no portal, **no backfill of `guardians` from the free-text columns**, and no ruling on registering a guardian from inside the admission flow.
**15. Risk if implemented incorrectly** A `parent_id` column silently contradicts OD-3 by making one direction unrepresentable. Any payer or discount field imports an undecided financial rule into a structural one, which is precisely what OD-8 exists to prevent. **Two further risks A1 introduces:** adding `autocommit_block` to a *new*-enum migration, and adding a unique constraint on `guardians` — the latter would impose a deduplication policy no source provides and §18.10 explicitly withholds.
**16. Expected token/context scope** **L**

---

### ACT-27 — Guardian context on the Admission record — **UNBLOCKED 2026-08-24 (GOV-01 + GOV-02)**

**1. Act ID** ACT-27
**2. Domain** Admission + the guardian owner **— the Students BC (ADR-037 §18.2). Admission is the consumer, never the owner: §18.6 forbids any admission route from writing, updating or deleting a `guardians` row.**
**3. Objective** Replace the two free-text guardian columns on the admission request with a reference to a real guardian, so a returning family is recognised rather than retyped.
**4. Product Truth sections used** §3.1, §4.2, §4.3, §26, §29 OD-3
**5. Owner decisions required** **Ruled (OD-3)** on the relationship; the owning context comes from GOV-02 **— and has arrived: the Students BC. No owner involvement remains for this act.**
**6. ADR/governance dependency** ~~**GOV-02**, and **GOV-01 if the guardian is captured at any pipeline stage that does not yet exist.**~~ **BOTH SATISFIED 2026-08-24** — GOV-02 as ADR-037 §18 (Amendment A1) and GOV-01 as ADR-033 §19 (Amendment A1), the same day. **ADR-033 is not amended by GOV-02**: §18.6 rules the admission column a *reference*, and R-4 forbids an entity, a copy and a snapshot — a stored id is none of those.
**7. Backend changes** A guardian reference on the admission request, with the free-text columns retained for historical rows. **Read-and-link only** — the admission slice may select and reference guardians, and per §18.10 item 9 whether a guardian may be *registered* from inside the admission flow is **not decided**, so this act must not add one; it is buildable without settling that.
**8. Frontend changes** Guardian search and reuse in the admission and registration flows. **Reuse is operator-selected** (§18.10 item 1): search may return several rows and the operator picks. No automatic match, no "same phone ⇒ same guardian" inference.
**9. Database/migration changes** Additive nullable reference column. Historical free-text values are preserved, since history is never silently deleted. **AUTHORIZED SHAPE: `admission_requests.guardian_id`, nullable, identity-only, FK → `guardians.id` (§18.5/§18.6) — the mirror of ADR-037 R-7's identity-only anchor.** `admission_requests.guardian_name`/`guardian_phone` are **left untouched**, per field 12 below, and **never synchronised with the reference by code**.
**10. Permissions required** ~~Per GOV-02.~~ **ZERO NEW CODES.** Guardian read/search reuses `students.view`; setting the reference on an admission request is gated by the existing admission permissions that already gate writing that row. No `guardians.*` code.
**11. Tests required** A reuse test proving a second child attaches to the existing guardian rather than creating a duplicate; a test that historical free-text rows remain readable; tenant isolation. **The reuse test asserts operator-selected reuse** — that linking a second child to a guardian the operator chose creates no second `guardians` row — **not** that the system deduplicated. Add a test that no admission route can create, update or delete a `guardians` row.
**12. Acceptance criteria** A returning guardian is found and reused; no historical value is destroyed; Arabic guardian names follow P-07 if and only if GOV-02 authorizes a guardian entity that can carry them. **The conditional is now met: `guardians.full_name_ar` exists (§18.5), so P-07 applies — and with it P-07's prohibition: no transliteration, no auto-fill from `full_name`.**
**13. Dependencies on previous acts** GOV-02 **(landed)**, ACT-26 **— which must ship first: the FK has no target until `guardians` exists**. After ACT-04 and ACT-13, which touch the same screens and schema.
**14. Explicit non-goals** No sibling discount, no family invoice, no shared payment allocation — option C in §16.1 is architecturally excluded, since `payments.invoice_id` is a single non-null FK and `payment_allocations` is on the ADR-035 rejected list. **Also out: backfilling the reference from the free-text columns (§18.10 item 8), registering a guardian from the admission flow (item 9), and any guardian write from an admission route (§18.6).**
**15. Risk if implemented incorrectly** Dropping the free-text columns destroys history. Presenting a family total anywhere builds family billing, which has no rule content and is contradicted by the field evidence of three separate receipts. **One further risk A1 introduces:** making the reference NOT NULL, or letting an admission route upsert a guardian, would move ownership into Admission and contradict ADR-033 R-4 — which GOV-02 deliberately left standing verbatim.
**16. Expected token/context scope** **M**

---

### Phase 8 summary

| | |
|---|---|
| **What can be implemented now** | ~~**Nothing.**~~ **Both — ACT-26 then ACT-27** — since GOV-02 was ratified on 2026-08-24 as ADR-037 §18 (Amendment A1). ACT-26 first: the FK ACT-27 adds has no target until `guardians` exists. Scope is pinned, not open: two tables, one new PG enum, one nullable identity-only FK, **zero new permission codes**. |
| **What is blocked** | ~~Guardian identity, guardian search and reuse, sibling derivation, family grouping.~~ **The nine items ADR-037 §18.10 leaves undecided** — deduplication and merging, guardian deletion, whether a student *must* have a guardian, a primary/emergency contact, guardian-as-payer, family billing and the sibling discount, a parent portal, backfilling `guardians`, and whether a guardian may be registered from inside the admission flow. **Plus family grouping itself:** `household`, `family_account`, `family_id` and a `Sibling` entity remain forbidden — siblings are a **query** over `student_guardians`. |
| **What must be decided first** | ~~**GOV-02** — the owning context. ACT-27 additionally needs **GOV-01** if guardian capture attaches to a pipeline stage that does not yet exist.~~ **Nothing any more.** GOV-02 named the owner — the Students BC — and GOV-01 landed the same day, so ACT-27's pipeline condition is satisfied too. Family billing, sibling discount and the payer model stay blocked behind **GOV-10** and are explicitly *not* unlocked by finishing this phase: §18.7 discharges §16.2 **blocker 1 only**, and blockers 2, 3 and 4 stand. |

---

## PHASE 9 — COORDINATOR STAFFING

**BLOCKED — GOV-11**, which is an implementation authorization rather than a product ruling and is therefore the cheapest block in the plan to clear.

---

### ACT-28 — Teacher assignment API and coordinator UI

**1. Act ID** ACT-28
**2. Domain** Group / Teacher
**3. Objective** Make "who teaches Group A?" answerable, by exposing the Group-owned teacher assignment that already exists in the domain.
**4. Product Truth sections used** §8.2 G-5, §9 T-2, T-3, T-4; §21.2 (coordinator staffing MISSING); §26 (teacher assignment)
**5. Owner decisions required** **None.** The product decision is DECIDED under BD-005. The domain and the `group_teacher_assignment` table exist with zero rows, no API and no UI.
**6. ADR/governance dependency** **GOV-11** — an authorization naming the permission gate, since no new vocabulary may be created without a decision (R-8).
**7. Backend changes** Assign, unassign and list endpoints over the existing domain and table, consulting `teacher_subject_capability` if GOV-11 requires capability checking.
**8. Frontend changes** `frontend/src/screens/GroupDetail.tsx` — show and manage the assigned teacher; show a teacher's groups on the teacher detail screen.
**9. Database/migration changes** **None.** The table exists.
**10. Permissions required** Per GOV-11 — `teaching.*` or `groups.*`. No new code without that ruling.
**11. Tests required** Assign, unassign and list tests; an authorization test; a tenant-isolation test; **a test that no salary or compensation field is exposed**, since T-8 records a live defect where any holder of `teachers.view` can read `teachers.salary`.
**12. Acceptance criteria** The coordinator can answer "who teaches Group A?" from the group; assignment is owned by Group, as BD-005 requires; no compensation data is exposed by any new surface.
**13. Dependencies on previous acts** GOV-11. Independent of every other implementation act.
**14. Explicit non-goals** No compensation, rate, payroll or salary — all blocked by GOV-06. No scheduling logic. No conflict detection, which belongs to the NOT_DECIDED Scheduling BC.
**15. Risk if implemented incorrectly** A teacher-detail surface that includes salary widens the existing T-8 defect to a new screen while GD-6 is still unruled.
**16. Expected token/context scope** **M**

---

### Phase 9 summary

| | |
|---|---|
| **What can be implemented now** | **Nothing yet**, but this is the cheapest block in the plan to clear — GOV-11 is an XS authorization over an already-decided capability, and the domain and table already exist. |
| **What is blocked** | The teacher-assignment API and the coordinator staffing UI. |
| **What must be decided first** | **GOV-11**, naming the permission gate. |

---

## PHASE 10 — FINANCE BEYOND THE CERTIFIED CHAIN

**BLOCKED — GOV-04, GOV-05, GOV-10.** The certified chain — enrollment to contract to invoice to payment, with refund and receipt — is DECIDED, implemented, and outside this phase. Everything here waits on a ruling, and §15.3 states the block without qualification: no Finance business rule beyond the existing chain may be implemented until GD-1 is answered.

The whole Finance model has been exercised once: 1 contract, 1 invoice, 1 payment, 0 refunds. The refund path is certified, permissioned, UI-complete and has never run.

---

### ACT-29 — Billing cadence implementation

**1. Act ID** ACT-29
**2. Domain** Finance
**3. Objective** Implement whichever billing model GOV-04 ratifies.
**4. Product Truth sections used** §15.1, §15.3, §15.4, §17.4, §26 (billing cadence), §27 Tier 1, §29 OD-6
**5. Owner decisions required** **GD-1, wholly undecided.** OD-6 explicitly withheld resolution.
**6. ADR/governance dependency** **GOV-04, mandatory.** The scope of this act is unknowable until then: ratifying one-shot makes it a documentation act with almost no code, while ratifying monthly billing makes it the largest backend act in the plan.
**7. Backend changes** Unknown until GOV-04. If monthly: a billing period model, a generation trigger, pro-ration, due-date handling and an overdue state — none of which exist.
**8. Frontend changes** Unknown until GOV-04.
**9. Database/migration changes** Unknown until GOV-04.
**10. Permissions required** Existing `finance.*` codes, unless GOV-04 authorizes more.
**11. Tests required** Determined by the ruling. In either case the F-4 and F-5 invariants must be re-proven: money stays `Numeric(12,2)` in DZD, overpayment stays impossible, payments stay write-once immutable, and invoice totals never change.
**12. Acceptance criteria** The implemented model is the ratified one; every BR-FIN rule GOV-04 retires disappears from the code and the documents together; no invariant of the certified chain is weakened.
**13. Dependencies on previous acts** GOV-04. After ACT-11, so the read model exists before cadence changes what it reports.
**14. Explicit non-goals** No cash, change, expense or payroll — those are GOV-06 and may not be inserted into the AR context. No pricing (GOV-05). No discount rules (GOV-10). No credit or credit transfer, which is rejected vocabulary and OUT_OF_SCOPE.
**15. Risk if implemented incorrectly** §15.3 records that this is not a set of missing features but a different billing model, and that every downstream absence follows from it. Implementing half of one model and half of the other produces a system whose invoices no document explains.
**16. Expected token/context scope** **XL if monthly is ratified — must be split before starting. XS if one-shot is ratified.**

---

### ACT-30 — Pricing producer and carrier

**1. Act ID** ACT-30
**2. Domain** Group / Books / Finance boundary
**3. Objective** Implement whatever GOV-05 rules about who produces a price and which artifact carries it.
**4. Product Truth sections used** §8.2 G-4, §13.3, §17.1, §17.2, §26 (pricing rows), §27 Tier 2, §29 OD-7
**5. Owner decisions required** **GD-3 and GD-4, both wholly undecided.** OD-7 withheld resolution.
**6. ADR/governance dependency** **GOV-05, mandatory.**
**7. Backend changes** Unknown until GOV-05. If pricing formally stays manual, this act does not exist and its absence is recorded instead.
**8. Frontend changes** Unknown until GOV-05.
**9. Database/migration changes** Unknown. §17.1 records that not one link of the documented pricing chain exists: no price column on `groups`, no `GroupPriceSet` producer, no `PriceSnapshot`.
**10. Permissions required** Per GOV-05, which must state who may set a price.
**11. Tests required** Determined by the ruling; must include a precedence test if more than one carrier is permitted.
**12. Acceptance criteria** The producer and carrier match the ruling; if two carriers are permitted, precedence is deterministic and tested; the audit gap §17.1 describes — two contracts for the same level differing silently — is closed or explicitly accepted.
**13. Dependencies on previous acts** GOV-05.
**14. Explicit non-goals** No discount rules of any kind (GOV-10). No book sale, stock or purchase history, a NOT_DECIDED capability family. No sibling or family pricing (OD-8).
**15. Risk if implemented incorrectly** Two carriers without a precedence rule reproduces in code the ambiguity CR-3 records in the documents.
**16. Expected token/context scope** **L**

---

### ACT-31 — Discount audit fields

**1. Act ID** ACT-31
**2. Domain** Finance
**3. Objective** Restore the authorizing actor and the reason on every discount, or record that BR-FIN-032 was withdrawn.
**4. Product Truth sections used** §17.2, §17.3, §26 (discount audit fields), §27 Tier 3
**5. Owner decisions required** **GD-7.** BR-FIN-032 requires the actor and reason; the surviving column carries neither, so money is reduced today with no recorded reason.
**6. ADR/governance dependency** **GOV-10, mandatory.**
**7. Backend changes** If restored: additive nullable actor and reason on the contract discount, captured at write time. The entity that once carried them was rejected with the island and must not be resurrected — §18.4 applies by analogy.
**8. Frontend changes** A reason input on the contract form, if restored.
**9. Database/migration changes** Additive nullable columns, if restored.
**10. Permissions required** Existing. Approval thresholds are a separate NOT_DECIDED rule (BR-FIN-019/020) and are not part of this act.
**11. Tests required** A test that a discount records actor and reason; a test that historical discounts without them remain valid; an authorization test.
**12. Acceptance criteria** The audit gap is closed, or the rule is formally withdrawn — not left in the current state where the rule is live and the code cannot honour it.
**13. Dependencies on previous acts** GOV-10.
**14. Explicit non-goals** No discount *types* — sibling, family, early payment, manual, scholarship, promotion and referral are each NOT_DECIDED or non-existent, and the four P-FIN-02 parameters were never implemented. No approval threshold. This act records who and why; it defines no discount rule.
**15. Risk if implemented incorrectly** Adding a discount type enumeration while implementing the audit fields creates the rule content GD-12 and the other discount decisions are supposed to produce.
**16. Expected token/context scope** **M**

---

### Phase 10 summary

| | |
|---|---|
| **What can be implemented now** | **Nothing.** |
| **What is blocked** | Billing cadence, outstanding, aging, overdue, reminders, delinquency, installments, pro-ration, invoice line items, Study-Contract auto-creation, pricing, discount audit fields, discount types, receipt-generation policy. |
| **What must be decided first** | **GOV-04** (GD-1, the highest-priority Finance ruling), **GOV-05** (GD-3 / GD-4), **GOV-10** (GD-7, GD-9, GD-12, E-14, CR-11). |

---

## PHASE 11 — FINANCIAL OPERATIONS AND THE OPERATIONS CENTER

**BLOCKED, AND NOT SCOPEABLE.** No acts are listed, and that is a finding rather than an omission.

**Financial Operations (GOV-06 / PT-C1).** OD-4 affirmed the primary-source evidence for the cash register, change, cash movements, expenses, teacher compensation, payroll and treasury, and explicitly withheld resolution. §18.2 calls this the single largest scope question facing EduNova. Until GOV-06 rules, no act here can be written without inventing the bounded context whose existence is the question. Three constraints already bind whatever comes: none of it may be inserted into the AR Finance BC; the rejected `CashSession` island is not the starting point; and the compensation model must be read from T1 164,124–164,181 rather than treated as greenfield.

Change (الفكة) deserves a separate note. §25 PT-C4 identifies it as the smallest coherent slice and the one seam where this scope touches shipped, certified payment code. A cash payment of 2000 DA against 1750 DA due is recorded as 1750; the 2000 in and the 250 out are invisible. That is correct for AR and incomplete for the cash box. It is tempting precisely because it is small, and it is blocked precisely because it touches certified code.

**Operations Center (GOV-07 / PT-C2).** OD-5 withheld authorization, and only the owner may open it. Even with authorization it cannot be *scoped* before GOV-01 and GOV-06, because §21.1 records what its queues are made of: the Reception queue is largely the Admission pipeline, the Manager queue is group recommendations plus compensation approvals, and the Accountant queue is almost entirely PT-C1. A work-item model built before those exist would have nothing to consume.

**The standing prohibition, restated because this is where it will be tested.** No task list, "my tasks" panel, approval queue, reminder surface or work item may be added to Reception, the Dashboard, or any other workspace as an approximation. §27 Tier 1 is explicit that a partial version bolted onto an existing screen is the prohibited thing, not a lesser version of it.

| | |
|---|---|
| **What can be implemented now** | **Nothing.** |
| **What is blocked** | Cash register, change, cash movements, expenses, payroll, compensation policy, treasury, work items, task lists, approval queues, reminder surfaces, the four-layer architecture, role-specific work queues. |
| **What must be decided first** | **GOV-06**, a Discovery act rather than an implementation act. **GOV-07**, an owner-only authorization that additionally cannot be scoped before GOV-01 and GOV-06. |

---

## THE MINIMUM VIABLE VERTICAL SLICE

The mandate asks for the smallest slice that can be implemented **and tested end to end** without crossing an unresolved governance decision. There is exactly one, and it is narrower than it first appears.

**The slice: the Admission record, repaired end to end — ACT-04, ACT-05, ACT-06, then ACT-13.**

**Why this is a genuine vertical slice.** It runs the full stack: domain entity, domain event, application command and handler, DTO, persistence table and mapper, an additive migration, the API schema, the route, the typed API client, and two screens. It is testable at every layer, and the Student BC provides a complete reference implementation to copy for the largest part of it. When it lands, one thing is demonstrably true that is not true today: **an applicant recorded in Arabic at the counter keeps their Arabic name, is traceable forward to the enrollment they produced, and carries a readable note history.**

**Why it crosses no unresolved decision.** Every element is on the Product Truth safe list at §27 and §30. It adds no pipeline state, no contact attempt, no follow-up date, no recommendation, no management decision, no placement artifact, no guardian entity, and no financial field. It creates no permission vocabulary. Its two migrations are additive and nullable. It survives whatever GOV-01 rules, because a record repair is orthogonal to a workflow restoration.

**What the slice deliberately does not include, and why:**

| Tempting addition | Why it is excluded |
|---|---|
| A guardian Arabic name | Would begin modelling a guardian entity — blocked by GOV-02. **Still excluded after GOV-02: the entity lives in the Students BC (`guardians.full_name_ar`), so this is ACT-26/ACT-27 work, not a column here** |
| A follow-up date field | First-class workflow data — blocked by GOV-01 |
| Turning notes into contact attempts | Structured business history — blocked by GOV-01 |
| A `WAITING` status label | A state the system cannot enter — blocked by GOV-01 |
| Inverting the handoff ordering | Workflow rather than record — ACT-22, blocked by GOV-01 |

**Prerequisite.** ACT-01, ACT-02 and ACT-03 should land first. They are correctness work on the same screens, and the optimization order puts correctness before data-model work. ACT-01 in particular removes a live wrong-student risk and is the only act in the plan with no upstream dependency of any kind.

---

## IMPLEMENTATION ORDER

Numbered in exact execution order. Governance acts are interleaved at the point where they unblock work.

| # | Act | Class | Gate |
|---|---|---|---|
| 1 | **ACT-01** — retire the legacy `/attendance` route | READY | none |
| 2 | **ACT-02** — honest placeholders, no UUID as a primary label | READY | none |
| 3 | **ACT-03** — human-readable status labels | READY | none — limited to the three live statuses |
| 4 | **ACT-04** — Arabic name fields on Admission | READY | none |
| 5 | **ACT-05** — `enrollment_id` traceability | READY | none |
| 6 | **ACT-06** — `GET /admission-requests/{id}/notes` | READY | none |
| 7 | **ACT-13** — surface the repaired Admission record | READY | ACT-04, ACT-05, ACT-06 |
| 8 | **ACT-07** — registration wizard resume affordance | READY | none |
| 9 | **ACT-08** — teacher default "my lessons" filter | READY | none |
| 10 | **ACT-09** — server-side lesson date filter | READY | ACT-08 |
| 11 | **ACT-10** — server-side enrollment group filter | READY | none |
| 12 | **ACT-12** — bulk atomic attendance save | READY | ACT-01 + engineering authorization |
| 13 | **ACT-11** — student-account aggregation and `OVERPAID` cleanup | READY | engineering authorization |
| 14 | **ACT-14** — Student 360 tabbed and deep-linkable | READY | ACT-02, ACT-11 |
| 15 | **GOV-11** — authorize the teacher-assignment slice | GOVERNANCE | none |
| 16 | **ACT-28** — teacher assignment API and coordinator UI | READY | GOV-11 — ratified |
| 17 | **GOV-01** — ADR-033 amendment | GOVERNANCE | none — records a ruling already made; **ratified 2026-08-24 as ADR-033 §19 (Amendment A1)** |
| 18 | **GOV-03** — placement ownership | GOVERNANCE | ~~owner decision~~ **none — OD-2 left ownership "explicitly to architecture"; ratified 2026-08-24 as ADR-033 §20 (Amendment A2)** |
| 19 | **GOV-02** — party model ownership | GOVERNANCE | ~~owner decision~~ **none — OD-3 left the owning context "explicitly to architecture"; ratified 2026-08-24 as ADR-037 §18 (Amendment A1): the Students BC owns guardian identity** |
| 20 | **GOV-04** — billing cadence | GOVERNANCE | owner decision |
| 21 | **GOV-05** — pricing ownership and carrier | GOVERNANCE | owner decision |
| 22 | **GOV-08** — canonical roles and salary visibility | GOVERNANCE | owner decision |
| 23 | **GOV-09** — wizard payment and placement fee | GOVERNANCE | owner decision |
| 24 | **GOV-10** — remaining Finance rulings | GOVERNANCE | owner decision; ~~GD-12 needs GOV-02~~ **GOV-02 landed 2026-08-24, so GD-12 is now derivable in structure — but the sibling discount itself is still an owner decision that OD-8 withheld** |
| 25 | **GOV-06** — Financial Operations Discovery | GOVERNANCE | owner decision |
| 26 | **GOV-07** — Operations Center authorization | GOVERNANCE | **owner only**; scopeable only after GOV-01 and GOV-06 |
| 27 | **ACT-17** — pipeline states and permanent history | READY | GOV-01 — ratified (A1 §19.3–§19.5) |
| 28 | **ACT-18** — contact attempts | READY | GOV-01 ratified; ACT-17 |
| 29 | **ACT-19** — follow-up dates and the reception queue | READY | GOV-01 ratified (A1 §19.5 settles where the date lives); ACT-18 |
| 30 | **ACT-20** — demand aggregation and recommendation | BLOCKED | GOV-01 ratified, ACT-17, **but still blocked on a threshold specification** |
| 31 | **ACT-21** — management decision record | READY | GOV-01 ratified (A1 §19.5, §19.7); ACT-17 — **the ACT-20 dependency is severed**: A1 §19.5 makes the recommendation a read model, so the decision record does not depend on it |
| 32 | **ACT-22** — correct the enrollment handoff ordering | READY | GOV-01 ratified (A1 §19.4 narrows `RequestEnrollment` to `CONFIRMED → ENROLLED`); ACT-05, ACT-17 |
| 33 | **ACT-23** — `requires_placement_test` on Program | READY | GOV-03 ratified (A2 §20.2 puts the flag on `programs`; §20.8 releases exactly that one column) |
| 34 | **ACT-24** — placement test, result, recommended level | READY | GOV-03 ratified; ACT-23. ~~**plus a mapping specification**~~ **the mapping-specification dependency is severed**: A2 §20.6 rules the recommended level *recorded*, never derived |
| 35 | **ACT-25** — placement gate on approval | READY | GOV-01 and GOV-03 both ratified; ACT-17, ACT-23, ACT-24. A2 §20.7 makes it a **guard on the existing `Confirm`**, so A1's §19.4 matrix is untouched |
| 36 | **ACT-26** — guardian identity and link | ~~BLOCKED~~ **READY** | GOV-02 — ratified (A1 §18.5 pins the scope); after ACT-04 |
| 37 | **ACT-27** — guardian context on Admission | ~~BLOCKED~~ **READY** | GOV-02 — ratified; GOV-01 — ratified; **ACT-26 must ship first** |
| 38 | **ACT-29** — billing cadence implementation | BLOCKED | GOV-04 |
| 39 | **ACT-30** — pricing producer and carrier | BLOCKED | GOV-05 |
| 40 | **ACT-31** — discount audit fields | BLOCKED | GOV-10 |
| 41 | **ACT-15** — documentation synchronization | READY | GOV-12; run last so it captures everything above |
| 42 | **ACT-16** — realistic demo data | READY | DB-write authorization; after ACT-04 and ACT-05 |

**Notes on the ordering.**

Items 1 through 14 can run today, in that order, with no owner involvement at all. That is fourteen acts of real work available before a single ruling arrives.

GOV-11 and ACT-28 sit at 15 and 16 because GOV-11 is an XS authorization over an already-decided capability whose domain and table are already built — the cheapest unblock in the plan, and it makes the coordinator's core staffing job possible for the first time.

GOV-01 sits at 17 rather than at 1 despite unblocking the most work, for one reason: the fourteen acts before it are genuinely independent of it and require nothing from the owner. If the owner is available sooner, GOV-01 should move to position 1 without disturbing anything else, because no ready act depends on it. **It ran in place at 17 and was ratified on 2026-08-24 as ADR-033 §19 (Amendment A1); Phase 6 is now the ready work.** **GOV-03 then ran in place at 18 and was ratified the same day as ADR-033 §20 (Amendment A2), so Phase 7 is ready too.** Both were performable without the owner for the same reason: their field 5 records that the product question is already ruled and *"the remaining question is architectural"* — OD-2 says so in terms. **GOV-02 at 19 had the identical shape and was likewise performable: it ran in place at 19 and was ratified the same day as ADR-037 §18 (Amendment A1), so Phase 8 is ready too. The seven governance acts at 20–26 are not** — GOV-04 through GOV-10 need decisions the owner explicitly withheld (OD-4 through OD-7), and no architectural reading can substitute for them.

GOV-06 and GOV-07 come last among the governance acts because they are the largest scope questions and both benefit from the AR boundary being settled first.

ACT-15 runs at 41 so the documentation sweep captures the outcome of everything above it in one pass instead of several.

---

## FIRST IMPLEMENTATION ACT

### ACT-01 — Retire the legacy `/attendance` route

**Exactly one act. It is not implemented by this plan.**

**Why this one.**

*Safest.* It is the only act in the plan with no upstream dependency of any kind. It touches frontend routing alone: no schema, no migration, no API contract, no permission code, no business rule, and no product decision. It cannot conflict with any governance ruling because it asserts nothing about what the product is — it enforces a decision (§11 A-4) that was already taken and is currently violated in code.

*Highest value.* It is the only P0 in the ready set. Product Truth does not call it a missing feature; it calls it a live wrong-student data-entry risk. The legacy screen presents UUID slices as primary labels for sessions, enrollments and students, which means a user recording attendance there is matching people by identifier fragment. Every other ready act improves something; this one stops something.

*Foundational.* It removes the second attendance surface. Without it, ACT-02 would have to fix UUID labels on a screen that is scheduled to disappear, and ACT-12 would have to decide whether the bulk atomic save also serves the legacy path. Retiring it first means the workspace is genuinely the only primary attendance surface, as A-4 requires, and every later attendance act has one target instead of two.

**Scope, restated for the implementing session.**

`frontend/src/App.tsx:122` — replace the `<Attendance />` element on `/attendance` with a redirect to `/attendance/workspace`. Retire `frontend/src/screens/Attendance.tsx` and its imports once nothing references it. Check `AppShell.tsx` for navigation pointing at the legacy path. Add a routing test asserting `/attendance` reaches the workspace; update `AppShell.test.tsx` if it asserts on the legacy route; `AttendanceWorkspace.test.tsx` must pass unchanged.

**Non-goals for that session:** no bulk atomic save (that is ACT-12), no attendance corrections (rejected vocabulary, OUT_OF_SCOPE), no change to who may record attendance (ADR-032 fixes the actor model), and no attendance thresholds (A-5, NOT_DECIDED).

**Expected scope:** XS.

**The runner-up, and why it is second.** ACT-04 is the more foundational act in an architectural sense — it opens the vertical slice that ACT-05, ACT-06 and ACT-13 complete, and it is the largest single step toward an Admission record that matches Product Truth. It is second because it carries a migration and ACT-01 does not, and because the optimization order this plan was given puts correctness ahead of data-model work. A live wrong-student risk outranks a lost Arabic name.

**STOP.** ACT-01 is identified, not implemented. No code was written by this act.

---

## SAFETY VERIFICATION

Executed read-only at the close of this act.

- `git status --porcelain` — **97 modified files, 161 untracked entries**, identical to the pre-act capture except for the single new file this act produced, `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md`, which is untracked. No tracked file was modified.
- `git diff --name-only` — **97 files**, unchanged from the pre-act capture. Every entry is pre-existing WIP that was present before this act began.
- `git diff --cached --name-only` — **empty**. Nothing staged.
- `git log -1` — `b506d9d feat(frontend): add UX-03 reception workspace`, unchanged. Branch `feat/frontend-ux-01`.
- `alembic heads` — `d4e5f6a7b8c9 (head)`. Single head, unchanged.
- `alembic current` — `d4e5f6a7b8c9 (head)`. Equal to head. No migration was generated, applied or downgraded.
- Database access was limited to the single read `alembic current` performs against `alembic_version`. No INSERT, UPDATE, DELETE or DDL, and no business data was read.
- `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` was **read only** and is byte-identical to its state at the start of this act.

```
MASTER IMPLEMENTATION PLAN = COMPLETE
ACTS DEFINED = 12 governance + 31 implementation
READY TO START WITHOUT ANY RULING = 14 implementation acts
FIRST IMPLEMENTATION ACT = ACT-01 (identified, NOT implemented)
CONFLICTS RESOLVED BY THIS ACT = NONE
NOT_DECIDED ITEMS RESOLVED BY THIS ACT = NONE
BUSINESS RULES INVENTED = NONE
SOURCE CODE CHANGED = NO
DATABASE CHANGED = NO
MIGRATION CHANGED = NO
SEED CHANGED = NO
TESTS CHANGED = NO
UI CHANGED = NO
STAGED = NONE
COMMIT = NONE
IMPLEMENTATION = NOT AUTHORIZED
STOP
```

---

## Post-act correction — 2026-08-27 (ACT-15, authorized by GOV-12)

Nothing above this line has been edited, renumbered or reflowed. Every act specification keeps its field numbering; the execution order keeps its item numbers. Authority: `governance/EDUNOVA_GOV_12_DOCUMENTATION_SYNCHRONIZATION_AUTHORIZATION_ACT.md` §2 and §5–§6; Product Truth V3 §27/§30 safe-list item 10.

### Correction 1 — the Phase 0 arithmetic

The Phase 0 narrative states that **"the remaining eight each need an actual owner decision (OD-4 through OD-7 were explicitly withheld)."** The count is off by one, and the parenthetical shows why: it names **four** ODs for what the sentence calls eight items, and **no OD attaches to GOV-12 at all**. GOV-12 was counted among the owner-gated remainder when it is not owner-gated: Product Truth V3 §27/§30 **safe-list item 10** names documentation synchronization as safe to work on **without any further ruling**, and GOV-12's own field 5 records **"Owner decisions required: None."**

**The genuinely owner-gated acts are the seven at execution order items 20–26** — GOV-04, GOV-05, GOV-08, GOV-09, GOV-10, GOV-06, GOV-07 — exactly as Product Truth V3's blockade determination independently records (`ITEMS EXAMINED = 7`). Read "eight" as "**seven, plus GOV-12, which needs no ruling**". This is an arithmetic correction to a sentence, not a reclassification of any act: **every one of the seven remains blocked**, on OD-1 (wizard step 4 only), OD-4, OD-5, OD-6, OD-7 and OD-8, all still withheld.

### Correction 2 — execution order items 41 and 42

**Order item 41, ACT-15 (documentation synchronization, docs-only), is PERFORMED as of 2026-08-27.** Its gate — *"GOV-12 must authorize it first"* (field 6) — was discharged by GOV-12 on the same date. Field 12's acceptance criteria are met in full: the five stale load-bearing claims are corrected (the permission count, books, the wizard, the schedule UI, the student finance hub), **every correction is an appended dated block with nothing rewritten in place**, and `ADR_INDEX.md`, `CHANGELOG.md`, `HANDOFF.md` and `PROJECT_STATUS.yaml` were all included in the sweep as field 12 requires. Fields 7–11 hold: no backend, frontend, migration or permission change, and no test change. Field 13's advice — run last among the ready acts — was honoured: ACT-15 ran after ACT-27 closed, so the sweep captured one set of figures rather than several.

Field 15's risk — *"Rewriting history in place destroys the audit trail Product Truth depends on"* — was addressed structurally rather than by care alone: a correction that could not be made by appending was treated as out of scope by construction, per GOV-12 §6. Two candidate corrections were **declined on that basis**: the authorization-scope statements in `governance/EDUNOVA_IDENTIFIER_SYSTEM_IMPLEMENTATION_AUTHORIZATION_ACT.md:87` and `governance/EDUNOVA_REGISTRATION_UX_01_D1_SUBJECT_RATIFICATION.md:130`, which record what those acts authorized rather than what exists, and would have been falsified by "correction".

**Order item 42, ACT-16 (realistic demo data on the demo tenant), REMAINS BLOCKED.** It requires its own DB-write authorization, which GOV-12 §7 explicitly does not grant, and which Product Truth V3 §27/§30 safe-list **item 11** likewise flags as needing one. No such authorization exists as of this date.

### Correction 3 — figures stated across this plan

Where an act specification or the order narrative quotes a platform figure, that figure was current when written. As of 2026-08-27, verified at the close of ACT-27: single Alembic head **`b8c9d0e1f2a3`** · OpenAPI **167 paths / 226 methods** · backend suite **4270 passed + 4 skipped** · frontend suite **43 files / 428 tests passed** · **91** canonical permission codes across **23** families, plus one authorized-but-unassigned code (`admission.decide`). **No `guardians.*` family exists**: ACT-26 and ACT-27 added zero codes, as ADR-037 §18.9 required.

### Blockade status, restated unchanged

Items **20–26** remain blocked on withheld owner decisions. **ACT-29** (gated on GOV-04), **ACT-30** (GOV-05) and **ACT-31** (GOV-10) — order items 38–40 — remain blocked with their gates. The wizard-payment classification remains blocked on GOV-09; **Phase 11 in its entirety** on GOV-06 and GOV-07. **ACT-20** remains blocked on a demand-threshold specification that §8.2 G-2 records as absent from every source.

```
ACT-15 = PERFORMED (order item 41; docs-only; authorized by GOV-12)
PHASE 0 ARITHMETIC = CORRECTED (eight -> seven owner-gated + GOV-12, which needs no ruling)
OWNER-GATED ITEMS = 7 (order 20-26), ALL STILL BLOCKED
ORDER ITEM 42 (ACT-16) = BLOCKED, needs its own DB-write authorization
OWNER DECISIONS TAKEN = NONE
BUSINESS RULES INVENTED = NONE
SOURCE CODE / DATABASE / MIGRATION / SEED / TESTS / UI CHANGED = NO
DOCUMENTS REWRITTEN IN PLACE = NONE
STOP
```

---

## Post-act correction — 2026-08-28 (ACT-13 landed; recorded under §27/§30 safe-list item 10)

Nothing above this line has been edited, renumbered or reflowed — including the 2026-08-27 block, which remains the record of what was true on its own date. Authority for *this* block is Product Truth V3 §27/§30 **safe-list item 10** (documentation synchronization, safe without further ruling) and ACT-15 field 12's method: **append a dated outcome, never rewrite a claim in place.**

### Correction 4 — execution order item 7, ACT-13, is PERFORMED as of 2026-08-28

The 2026-08-27 block above states that ACT-15 *"ran after ACT-27 closed, so the sweep captured one set of figures rather than several,"* and reads field 13's advice as discharged. That was accurate for every act then landed. It was **not** the whole ready set: **order item 7, ACT-13 (surface the repaired Admission record), had been skipped rather than blocked** — a code-marker audit across order items 1–16 found every other act carrying between 1 and 25 marked files and `ACT-13` carrying **zero**. It is class READY, its field 5 records *"Owner decisions required: None"*, and its gate (ACT-04 + ACT-05 + ACT-06) had been discharged since Phase 2. Nothing was waiting on it; it had simply been passed over.

**It has now landed.** Field 8's three files were touched, plus two the field does not name and the act needed: `frontend/src/screens/EnrollmentsList.tsx` (the forward link's destination) and `frontend/src/screens/Admission.test.tsx` (field 11's tests). Field 12's four acceptance criteria are met: **no auto-translation** — P-07 is honoured by construction, with independent state, no cross-field effect, no derive control and blank → `null`; **Latin remains required and Arabic optional**; **a request with no `enrollment_id` shows no dead link**; and **the note history is read-only**, with no edit or delete affordance at any layer, per OD-1/BR-108. Field 14's six non-goals are each asserted **absent by test** rather than left as a promise, because field 15 names this screen as where the blocked workflow is most tempting to approximate. Report: `verification/EDUNOVA_V3_ACT_13_VERIFICATION_REPORT.md`.

### Correction 5 — the figures in Correction 3 above, restated for 2026-08-28

Correction 3 records the frontend suite at **43 files / 428 tests passed**, verified at the close of ACT-27. That sentence stands as written and is left in place. As of 2026-08-28, at the close of ACT-13, the frontend suite is **43 files / 442 tests passed** — **+14**, all of them new tests in `frontend/src/screens/Admission.test.tsx` (46 → 60). No test file was added, none deleted, none skipped, and none weakened; exactly one existing assertion was **strengthened** rather than relaxed.

Every other figure in Correction 3 is **unchanged**, and that is the load-bearing fact rather than an incidental one: single Alembic head **`b8c9d0e1f2a3`** · OpenAPI **167 paths / 226 methods** · backend suite **4270 passed + 4 skipped** · **91** canonical permission codes across **23** families plus the one authorized-but-unassigned `admission.decide`. ACT-13's fields 7, 9 and 10 each say "None", and the unchanged backend, migration and permission figures are the evidence that the act stayed inside its own layer. Nothing under `backend/` was written.

### Blockade status, restated unchanged

**The ready set is now exhausted.** Order items 1–14, 16 and 27–37 have all landed. What remains is blocked, on the same gates, with nothing newly available:

- Items **20–26** — the seven owner-gated governance acts — remain blocked on OD-4…OD-8, all still withheld.
- **ACT-20** (item 30) remains blocked on a demand-threshold specification that §8.2 G-2 records as absent from every source.
- **ACT-29 / ACT-30 / ACT-31** (items 38–40) remain blocked on GOV-04, GOV-05 and GOV-10.
- **ACT-16** (item 42) remains blocked on its own DB-write authorization, which GOV-12 §7 explicitly does not grant and which this block does not grant either.
- **Phase 11** in its entirety remains blocked on GOV-06 and GOV-07.

```
ACT-13 = PERFORMED (order item 7; class READY; scope M; gate ACT-04+05+06 discharged)
READY SET = EXHAUSTED (items 1-14, 16, 27-37 all landed)
FRONTEND SUITE = 43 files / 442 tests (was 428 at ACT-27 close; +14)
BACKEND / MIGRATIONS / PERMISSIONS / OPENAPI = UNCHANGED
OWNER-GATED ITEMS = 7 (order 20-26), ALL STILL BLOCKED
ORDER ITEMS 30, 38-40, 42 = BLOCKED, GATES UNCHANGED
OWNER DECISIONS TAKEN = NONE
BUSINESS RULES INVENTED = NONE
DOCUMENTS REWRITTEN IN PLACE = NONE
STOP
```

---

## Post-act correction — 2026-09-03 (ACT-16 CLOSED / PASS; governance registration only)

Nothing above this line has been edited, renumbered or reflowed — including the 2026-08-27 and 2026-08-28 blocks, each of which remains the record of what was true on its own date. In particular, **the 2026-08-28 block's statement that order item 42 is BLOCKED stands as written**: it was accurate on 2026-08-28, when no DB-write authorization existed. This block appends the outcome; it does not rewrite that claim. Method: ACT-15 field 12's — *append a dated outcome, never rewrite a claim in place.*

**This block registers a status. It grants nothing, decides nothing, and changes no product position.**

### Correction 6 — execution order item 42, ACT-16, is CLOSED / PASS as of 2026-09-03

**Its gate is discharged.** Every prior record of this item — the 2026-08-27 block's Correction 2, the 2026-08-28 block's blockade list, §749 field 6, §1281's order row, and Product Truth V3 §27/§30 safe-list item 11 — states that ACT-16 *"requires its own DB-write authorization"*. **That authorization was granted by the owner on 2026-09-03**, as an engineering authorization and explicitly *"NOT a product ruling"*, headed *"DEMO DATA ONLY… This is DATA SEEDING, not application feature development."* It has **no file under `governance/`**; the act's report transcribes its load-bearing clauses and deliberately declines to mint a pre-act authorization document after the fact. Filing one would be its own act, and is the owner's call.

**The act was performed, audited and closed.** Report: `verification/EDUNOVA_V3_ACT_16_VERIFICATION_REPORT.md`.

Field 12's acceptance criteria are met. *"The demo tenant holds enough data to exercise the shipped workflows end to end"* — the authorized areas each carry data, asserted against a live census rather than promised, and the count is bounded: **118 demo-tenant rows across 44 tables** on a virgin schema, against §8's *"do NOT create thousands of rows"*. *"No production tenant is touched"* — the seed proves the resolved tenant is the dedicated demo tenant before writing anything and refuses otherwise, with three refusal paths pinned by test. *"The seed is re-runnable"* — two consecutive live runs produced identical totals.

Field 11 asked for three tests; **twelve facts were tested**, across 12 functions / 14 cases, passing under both fixed and random ordering. Fields 7, 9 and 10 hold exactly: `backend/scripts/` only, **no application code**, no schema or migration change, no new permission code. Single Alembic head **`b8c9d0e1f2a3`** — unchanged.

Field 14's non-goals were honoured beyond their letter. The field forbids seeding *"no pipeline states, no contact attempts, no placement results, no guardians"* — written before Phase 6 and Phase 7 landed. Those four capabilities have since **shipped** (ACT-17, ACT-18, ACT-24, ACT-26/27), so seeding them is no longer seeding a capability that does not exist; what the field actually protects against is asserting an **unshipped** capability, and that prohibition held. The still-forbidden surfaces — cash movements, payroll, and the other sixteen on the authorization's §4 list — were **digest-checked before and after** and are byte-identical, with zero demo-tenant rows in each.

**OD-G7 is untouched.** Occupancy remains ACTIVE enrollment + `current_group_id`, min/max capacity remain declarations, occupancy did not enter `GroupResponse`, and no capacity is enforced.

### Correction 7 — two follow-ups are registered OPEN, and neither is an ACT-16 defect

**F-16-2 — LEGACY-ISSUE: Student model `tenant_id` mapping mismatch — OPEN / FOLLOW-UP.** `students.tenant_id` is `NOT NULL DEFAULT ''` (`backend/alembic/versions/e4f8a1b2c9d6_bcmp010_student_modernization.py:47–59`, which backfills once at upgrade time and leaves the default in force for later inserts), while `backend/app/models/student.py` maps `school_id` only and does not map or use `tenant_id`. Direct creation through that legacy model alone can therefore produce `tenant_id = ''` — a row associated with no tenant, which can **evade tenant fingerprints**. The certified path is correct today: `SqlAlchemyStudentRepository` filters and writes by `tenant_id` and refuses `add()` without one. ACT-16's test fixture sets the column explicitly, which is what makes its isolation evidence real. **Architectural / legacy-model hygiene, to be handled independently. NOT FIXED — no model, migration or schema was touched.**

**F-16-3 — DEV-DB: Interrupted ACT-16 seed debris pending owner-approved cleanup — PENDING OWNER DECISION.** A run interrupted at approximately 10:26 on 2026-09-03 left `admission_requests` `3fba1ed6-a1fa-4590-9e05-6a9e308fffd6` (CONFIRMED, *Amina Benali*, pointing at STU-DEMO3 / `7644bdc3-…`; children: 3 status-history rows, 2 contact attempts, 1 placement test, 0 management decisions) and `student_guardians` `2934d980-e84f-4b05-b694-714376f33298` (MOTHER, *Farida Benali*, STU-DEMO3). It is inert: the current seed probes do not adopt it, the two-run idempotency result is unaffected, and the subsequent run created the intended fresh request, which reached `ENROLLED`. **The rows have NOT been deleted** — deletion is destructive and ACT-16 authorized seeding only. **Explicitly NOT debris and not to be reclassified:** the 2026-08-15 `CANCELLED` request, the 2026-08-28 `CONFIRMED` request, the guardian row beginning `9f3a970e-…` (the seed adopts it), and the four `PENDING`/`PAUSED`/`WAITING_PLACEMENT` enrollments on STU-DEMO1/2/3 from 2026-08-15..17.

A third finding, **F-16-1**, was found *and fixed inside* ACT-16 and is closed: `certificate_configs` and `receipt_configs` were rewritten on every run, because `ConfigureReceiptHandler` and its certificate counterpart call `apply_update` unconditionally. The fix is in the seed — a `get_by_tenant` probe before writing — **not** in the handler, since changing the handler would have been application-code work this authorization does not grant.

### Correction 8 — the figures in Corrections 3 and 5, restated for 2026-09-03

Correction 3 records the backend suite at **4270 passed + 4 skipped** at the close of ACT-27, and Correction 5 restates it unchanged at the close of ACT-13. Both sentences stand as written. As of **2026-09-03**, with ACT-16's test module present, the backend suite is **4457 passed, 4 skipped, exit code 0**. The delta is the new module plus the tests that landed with Phase 6–8 acts between those dates.

Every other figure is **unchanged, and that is load-bearing rather than incidental**: single Alembic head **`b8c9d0e1f2a3`** · OpenAPI **167 paths / 226 methods** · **91** canonical permission codes across **23** families plus the authorized-but-unassigned `admission.decide` · frontend **43 files / 442 tests**. ACT-16 created no endpoint, no permission code and no migration, and touched no frontend file. Ruff is clean on `backend/scripts/demo/` and `backend/tests/scripts/`; the 4 pre-existing findings in `backend/scripts/seed_demo_data.py` (I001 ×3, B009) predate the act and were left untouched.

### Blockade status, restated unchanged

**Item 42 is the only line that changes.** Nothing else newly available:

- Items **20–26** — the seven owner-gated governance acts — remain blocked on OD-4…OD-8, all still withheld.
- **ACT-20** (item 30) remains blocked on a demand-threshold specification that §8.2 G-2 records as absent from every source.
- **ACT-29 / ACT-30 / ACT-31** (items 38–40) remain blocked on GOV-04, GOV-05 and GOV-10.
- **Phase 11** in its entirety remains blocked on GOV-06 and GOV-07.
- **ACT-16** (item 42) — **no longer blocked. CLOSED / PASS.** Its DB-write authorization was granted on 2026-09-03 and is discharged.

```
ACT-16 = CLOSED / PASS (order item 42; DB-write authorization granted and discharged 2026-09-03)
ORDER ITEM 42 = NO LONGER BLOCKED; every other blocked item KEEPS ITS GATE
BACKEND SUITE = 4457 passed, 4 skipped (was 4270 + 4 at ACT-13 close)
MIGRATIONS / PERMISSIONS / OPENAPI / FRONTEND = UNCHANGED
APPLICATION CODE CHANGED BY ACT-16 = NONE
F-16-2 STUDENT TENANCY MISMATCH = OPEN / FOLLOW-UP, NOT FIXED
F-16-3 DEV-DB DEBRIS = PENDING OWNER DECISION, NOT DELETED
DB MUTATIONS BY THIS REGISTRATION = 0
OWNER DECISIONS TAKEN = NONE
BUSINESS RULES INVENTED = NONE
DOCUMENTS REWRITTEN IN PLACE = NONE
STOP
```



