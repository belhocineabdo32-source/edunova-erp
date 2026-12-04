# Owner Decision Pack — EduNova ERP

**Document type:** Decision support — question set for the Project Owner
**Status:** **PREPARED — NOT RATIFIED — NO DECISION MADE — NO TECHNICAL DESIGN — NO IMPLEMENTATION**
**Date:** 2026-12-04
**Revision:** 1.0
**Authority:** Project Owner — Operative Architecture Authority (business questions); Architecture Board (technical questions)
**Implementation authorization:** **NONE**
**Technical design authorization:** **NONE**

> **What this document is.** A single navigator over the decisions that currently
> block completion, with one readable sheet per business decision and a compact
> register for the entitlement questions. It adds no rule, ratifies nothing, and
> creates no decision ID of record. Every "analytical note" below is analysis of
> the cited evidence — **not** a recommendation to adopt, and not an approval.
>
> **What it is not.** It is not an ADR, not a board minute, not a decision
> record, and not an authorization. A decision exists only when the Project
> Owner records it in a signed decision instrument. Marking an option in this
> file has no effect.
>
> **Session record (2026-12-04).** Four inputs were captured in
> `governance/OWNER-DECISION-RECORD-2026-12-04.md`: `I004-PQ-1` and `X-DP-01`
> are **recommendations awaiting signature**; `F-DP-06` and `F-DP-03` are
> **owner inputs awaiting signature**. That record is `RECORDED — NOT RATIFIED`,
> and this pack remains decision support. It does not change any sheet below.

---

## 0. How to use this pack

1. **Read the map (§1), then the sheets that matter now.** The pack is ordered by
   dependency, not by volume.
2. **Decide in writing.** Each sheet ends with a record slot. A decision is
   recorded when it is signed with an authority, a date, and (where relevant)
   an explicit scope limit. Until then the item remains open, whatever this
   document says.
3. **Separate the question from its implementation.** A business decision does
   not authorize schema, API, UI, permissions, migrations, or code. Every
   implementation still needs its own act and, where the repositories require
   it, its own board gate.
4. **Do not merge the three decision queues.** Finance/business model
   (`F-DP-*`), entitlement (`I004-PQ-*` / `I004-UVR-*`), and pilot operations
   (`X-DP-*`) have different authorities and different dependencies. They run in
   parallel; none silently answers another.

### 0.1 Decision-ID namespacing (mandatory)

The repository contains two colliding `D-1…D-8` sets. This pack namespaces
everything it references:

| Prefix | Source | Used for |
|---|---|---|
| `F-DP-*` | this pack | finance / books business model |
| `I004-PQ-*` | `backend/governance/I-004_PROJECT_OWNER_DECISION_QUEUE.md` | entitlement questions |
| `I004-UVR-*` | `backend/governance/I-004_UNIT_VALUE_REVALUATION_DECISION_QUEUE.md` | revaluation questions |
| `CPR-D-*` | `verification/CURRENT-PILOT-REASSESSMENT.md` §8.1 | roles, identity, scope, workspace, Operations Center |
| `P0C-D-*` | `verification/P0-CORE-COMPLETION-AUDIT.md` §15 | data, metadata, FK, stale records |
| `X-DP-*` | this pack | cross-cutting owner questions not owned by another queue |

### 0.2 Minimum decision set (the shortest path)

If the owner wants the smallest set that unblocks the most work, it is:

1. `I004-PQ-1` (sufficiency predicate) — root of the entitlement tree.
2. `F-DP-06` (prepaid / 8-lesson cycle) — prevents a wrong implementation.
3. `F-DP-03` (pricing ownership) — prerequisite for TD-07-A and books.
4. `X-DP-01` (guardian ranking) — one decision closes three surfaces.
5. `X-DP-02` (future-session attendance) — one decision closes a pilot defect.
6. `X-DP-06` (pilot IA / labels / 404 / test data) — one sitting, no code until decided.
7. `X-DP-08` (scheduling demand) — yes/no; keeps a dormant island dormant.

Everything else can follow without blocking these seven.

---

## 1. Decision map

| ID | Domain | Question (short) | Authority | Blocks | Reference |
|---|---|---|---|---|---|
| `F-DP-01` | Finance | Payer and family Billing Account | Owner + Board | F-DP-02, receipts payer, family model | BTR-001…004; family draft |
| `F-DP-02` | Finance | Payment allocation across obligations | Owner + Board | multi-child payments, credit | BTR-005; family draft |
| `F-DP-03` | Finance / Group / Books | Where price lives and when it is snapshotted | Owner + Board | TD-07-A G2, book sale price, discounts | BTR-015; B2 |
| `F-DP-04` | Books | What a book sale is (quantity, stock, student/enrollment, context) | Owner (+ Board authorization) | book sales schema/API/UI | B1/B3/B5/B6; Q-B1…Q-B6 |
| `F-DP-05` | Finance / Books | Whether a book sale creates a financial obligation | Owner + Board | books→Finance bridge, invoices | B4; BTR-009/010/012 |
| `F-DP-06` | Finance / Enrollment | Prepaid cycle and the “8 lessons” question | Owner (+ Board ratification) | `PaymentRecordedConsumer`, entitlement slice | BTR-016/017; ADR-047 |
| `I004-PQ-1` | Entitlement | Sufficiency predicate | Owner | whole sufficiency track | SP-DEC-1 |
| `I004-PQ-2` | Entitlement | UPDATE sub-reading U-1/U-2/U-3 | Owner | GQ-PE-6 | C-01/C-03 |
| `I004-PQ-3` | Entitlement | Quantity basis A/B/C | Owner | GQ-PE-6 arithmetic | C-02/C-09/C-10 |
| `I004-PQ-4` | Entitlement | Overconsumption rule (merge D-04/D-07) | Owner | recalculation, exceptions | C-06/C-07 |
| `I004-PQ-5` | Entitlement | Refund/reversal entitlement effect | Owner | D-06 | C-05 |
| `I004-PQ-6` | Entitlement | New correction event | Owner + Board | D-05 | C-11 |
| `I004-PQ-7` | Entitlement | Accumulation across version boundary | Owner | GQ-PE-6 (partial) | C-09 |
| `I004-PQ-8` | Entitlement | Proper remainder (R < UV) | Owner | Option A viability | C-10 |
| `I004-PQ-9` | Entitlement | `ABSENT` / SD-017 | Owner | consumption ratification | C-12 |
| `I004-PQ-10` | Entitlement | Ratify SD-022/031/033 | Owner | GQ-PE-8 | GQ-PE-8 §11.1 |
| `I004-PQ-11` | Entitlement | Add SD-023 to GQ-PE-8 deps | Owner | GQ-PE-8 (indirect) | GQ-PE-8 §7 |
| `I004-UVR-1…11` | Entitlement | Unit Value revaluation | Owner | revaluation track | UVR queue |
| `X-DP-01` | Students / Finance | Primary-guardian ranking | Owner | P0-4, P2-1, receipts, payer | CONFLICT-G1 / OD-3 |
| `X-DP-02` | Attendance | Future-session recording and absence rule | Owner | P1-7, SD-017 | PA-01 P1-7 |
| `X-DP-03` | Identity | Canonical roles incl. Receptionist | Owner | operator role set | CPR-D-1 |
| `X-DP-04` | Identity / Teacher | Principal → Teacher link | Owner | teacher workspace | CPR-D-2 |
| `X-DP-05` | Identity | Scope dimension and workspace landing | Owner | scoped permissions | CPR-D-3/D-4 |
| `X-DP-06` | Frontend | Pilot IA, labels, 404, forms, test data | Owner | P2-1/2/6/7/8/9 | PA-01 delta |
| `X-DP-07` | Data | Subject assignment, stale groups, metadata, codes | Owner | data hygiene | P0C-D-1/4/6/7/8 |
| `X-DP-08` | Scheduling | Is there documented business demand? | Owner | BCMP-013 HOLD | reconciliation §9 |
| — | TD-07-A | `B-01…B-07`, `D-07-01…09` | **Board** | group pricing | TD-07-A-FINALIZATION |
| — | Operations Center | Work queue | **Owner (withheld)** | GOV-07 | CPR-D-5 |

---

## 2. Finance and Books — business-model decisions

> **Common context.** ADR-035 froze V1 Finance as Accounts Receivable on three
> tables (`financial_contracts`, `invoices`, `payments`), anchored to
> enrollment. ADR-040 added refund *recording* only. The V1.1 target in
> `FINANCE-BUSINESS-TRUTH-RECONCILIATION-V1.1.md` is **not ratified** and its
> implementation is **not authorized**. The six sheets below are the six
> business decisions that document identifies; the book-specific options are
> reconciled with `FINANCE-BOOKS-OWNER-DECISION-GATE.md` §6.

### F-DP-01 — Payer and Family Billing Account

| Field | Content |
|---|---|
| **Question** | Is the payer a person/entity separate from the Student, and is there a Family Billing Account that owns obligations for several students? |
| **Why open** | BTR-001 (student ≠ payer) and BTR-002 (guardian ≠ billing account) are DEFERRED; BTR-003/004 (family account, multiple children) are NOT_IMPLEMENTED. ADR-035's frozen V1 has no payer field (OD-8). |
| **Option A** | Keep V1: each enrollment is independently financed; no payer entity. |
| **Option B** | Introduce a Billing Account (family) with many students and many enrollments; Finance obligations point to it. |
| **Option C** | Record payer name/relationship on the contract only (no entity, no shared account). |
| **Effect** | B/C require a Finance discovery + ADR; B adds an entity, relationships, permissions, UI, and a migration; C adds fields and a contract UI change but preserves enrollment anchoring. |
| **Unlocks** | F-DP-02 (allocation), receipts that name a payer, family statements, sibling discounts (later). |
| **Does not authorize** | Any schema, API, UI, permission, or code. No Finance scope expansion. |
| **Analytical note** | The family draft (`FAMILY_LEVEL_FINANCIAL_RESPONSIBILITY_GOVERNANCE_DECISION_PROPOSAL_DRAFT.md`) records five **ANALYTICAL SELECTIONS** — shared family responsibility, one payment across children, owner-held policy authority, partial allocation with family credit, approval for allocation correction — but explicitly **not ratified**. The pilot's current acceptance criteria do not require a Billing Account. |
| **Record** | Decision: ☐ A ☐ B ☐ C ☐ other: ______  Authority: ______  Date: ______  Scope limit: ______ |

### F-DP-02 — Payment allocation across obligations

| Field | Content |
|---|---|
| **Question** | May one payment satisfy several invoices/enrollments, and how is the allocation represented and corrected? |
| **Why open** | BTR-005 (single payment across siblings) is DEFERRED; ADR-035 rejected the island's allocation model. The family draft treats distribution as an analytical selection only. |
| **Option A** | One payment ↔ one invoice (current V1). |
| **Option B** | One payment with explicit allocation lines to invoices/enrollments; unallocated remainder stays as credit. |
| **Option C** | One payment with implicit oldest-first allocation and no stored lines. |
| **Effect** | B adds an allocation entity and UI; C needs a deterministic rule and audit trail; A needs nothing. |
| **Unlocks** | Family payments, sibling balances, credit handling. |
| **Does not authorize** | Ledger, double-entry, cash sessions, or automatic debt. |
| **Analytical note** | Allocation cannot be designed before F-DP-01 (who pays) and before the invoice model question (invoices currently have no line items). Option B is the only one that preserves an auditable link; this is an observation about auditability, not a selection. |
| **Record** | Decision: ☐ A ☐ B ☐ C ☐ other: ______  Authority: ______  Date: ______ |

### F-DP-03 — Pricing ownership and price snapshot

| Field | Content |
|---|---|
| **Question** | Where does the operational price live — Group configuration or the Finance contract — and is the agreed price snapshotted at contract creation? |
| **Why open** | BTR-015 says “operational pricing belongs to Group” but marks it NOT_IMPLEMENTED; TD-07-A is a technical design whose G1 is not closed; BOOK B2 (snapshot unit price) is OPEN. `groups.price` and `GroupPriceSet` do not exist. |
| **Option A** | Group owns a versioned price configuration; Finance consumes and snapshots it into the contract. |
| **Option B** | Price is entered per contract; Group carries no price. |
| **Option C** | Catalog price plus contract-level override. |
| **Effect** | A is TD-07-A's assumption and needs G1 closure before design; B is closest to V1 but leaves Group pricing undefined; C needs both a catalog price source and an override audit. |
| **Unlocks** | TD-07-A G2, book sale pricing (F-DP-04/F-DP-05), discounts (later), price history. |
| **Does not authorize** | `groups.price`, `GroupPriceSet`, `PriceSnapshot`, migrations, or G2. |
| **Analytical note** | The “1750 DA = 8 lessons” relationship is a business example, not a formula (ADR-047 §4). A price decision must not be inferred from it. TD-07-A is the technical vehicle for Option A; starting it before this decision reverses the dependency. |
| **Record** | Decision: ☐ A ☐ B ☐ C ☐ other: ______  Authority: ______  Date: ______ |

### F-DP-04 — What a book sale is

| Field | Content |
|---|---|
| **Question** | Which of the six book-sale decisions apply: quantity, inventory, student/enrollment relation, and academic context? |
| **Why open** | Book Sales are **NOT AUTHORIZED** (ADR-044 Phase 2). No quantity, price, or stock field exists. The six decisions in `FINANCE-BOOKS-OWNER-DECISION-GATE.md` §6 are NOT_DEFINED. |
| **Sub-question 1 — quantity** | ☐ one product per sale ☐ variable quantity ☐ package composition implies quantity. |
| **Sub-question 2 — inventory** | ☐ no stock tracking in the pilot ☐ stock tracking with decrement on sale ☐ stock tracking but manual adjustment. |
| **Sub-question 3 — student/enrollment** | ☐ student required, enrollment required ☐ student required, enrollment optional ☐ sale independent of both. (B5: enrollment optional needs a decision.) |
| **Sub-question 4 — academic context** | BookProduct belongs to exactly one Level (ADR-044 Q5, ratified). ☐ sale must follow the academic chain ☐ sale may occur outside it. (B6 rejects “no academic context”.) |
| **Effect** | Each “yes” adds schema, API, UI, and permissions; “no inventory” keeps the pilot catalog-only. |
| **Unlocks** | A book-sale slice; book purchase history (Q12). |
| **Does not authorize** | Any book-sale code, table, price field, stock field, or permission. |
| **Analytical note** | ADR-044 Q5 and Q12 are already ratified and constrain the answer: one Level per product and history that never overwrites. The remaining choices are genuine business choices, not code findings. |
| **Record** | Qty: ☐1 ☐N ☐package · Stock: ☐none ☐tracked ☐manual · Relation: ☐student+enrollment ☐student only ☐independent · Context: ☐required ☐optional  Date: ______ |

### F-DP-05 — Finance ↔ Books bridge

| Field | Content |
|---|---|
| **Question** | Must a book sale create a financial obligation (invoice/receivable), or is it a separate cash record outside Finance? |
| **Why open** | BTR-009/010/012 are OPEN; B4 (standalone sale creating its own invoice, independent of enrollment) is **REJECTED as stated** because it disconnects Books from the ratified enrollment-anchored model. Finance has no invoice line items. |
| **Option A** | Books-only cash record; no Finance obligation. |
| **Option B** | A sale creates a Finance obligation anchored to the student's enrollment; invoice lines are added. |
| **Option C** | A separate book receivable that is bridged to Finance later. |
| **Effect** | B requires invoice line items and an enrollment anchor; C creates a second receivables truth and is the highest-risk option; A keeps Finance unchanged but loses “required books are part of the obligation”. |
| **Unlocks** | Book sales with financial consequence; family statements that include books. |
| **Does not authorize** | A second ledger, a standalone invoice island, or any schema change. |
| **Analytical note** | Product Truth V4 treats required books as part of the financial obligation, which points away from A; B4 rules out the disconnected version of B. The remaining B/C choice is a scope-and-truth decision, not an implementation detail. |
| **Record** | Decision: ☐ A ☐ B ☐ C ☐ other: ______  Authority: ______  Date: ______ |

### F-DP-06 — Prepaid cycle and the “8 lessons” question

| Field | Content |
|---|---|
| **Question** | Is there a formally ratified prepaid lesson cycle, and is an 8-lesson cycle a governed rule? |
| **Why open** | BTR-016 (prepaid cycle) is OPEN and requires formal ratification; BTR-017 says the 8-lesson cycle is **NOT_FOUND** in any governance document. ADR-047 §4 says the 1750/8 relationship is a business example, not a formula, and that the session count comes from Group configuration. The `PaymentRecordedConsumer` stub hardcodes `total_lessons = 8`. |
| **Option A** | No formal cycle: entitlement derives from the financial basis plus Group session configuration per ADR-047. |
| **Option B** | An 8-lesson cycle is ratified as a business rule (must be recorded as such, with scope). |
| **Option C** | Another cycle (specify period and count). |
| **Effect** | A is the option consistent with the current ratified ADR-047 text; B/C require a new governance record and change the entitlement rule. |
| **Unlocks** | Activating any fee→entitlement slice; removing the hardcoded 8. |
| **Does not authorize** | Activating `PaymentRecordedConsumer`, schema, or the entitlement slice. |
| **Analytical note** | The hardcoded 8 is an implementation artifact, not evidence of a ratified rule. Answering “no 8-lesson rule” is a decision that prevents a wrong implementation; it is not itself an implementation authorization. |
| **Record** | Decision: ☐ A ☐ B ☐ C ☐ other: ______  Authority: ______  Date: ______ |

---

## 3. Entitlement — I-004 questions

> **Context.** `I-004_DECISION_0.md` records **Path B selected 2026-09-20** under
> the Project Owner, with implementation **NOT GRANTED**. The queue below is
> later (2026-11-13) and remains open; it does not reverse Decision 0. The
> conversation-approved D-01…D-07 register records approvals that are **not
> ratified** and depend on these questions.
>
> **The pack does not choose a predicate, a sub-reading, or a basis.** The
> sheets record the candidates and what each one costs.

### I004-PQ-1 — Sufficiency predicate (root)

| Field | Content |
|---|---|
| **Question** | What predicate decides that a financial contribution is “sufficient” to create or update entitlement? |
| **Candidates** | **A** FULL-BASIS-SATISFIED · **B** ENTITLEMENT-CREATING-CONTRIBUTION · **C** HYBRID / GOVERNED-POLICY · (the authority may select a materially different model). |
| **Depends on it** | D-01 and the whole sufficiency track; SP-DEC-2/3/4/6/7; any “sufficient” statement. |
| **Evidence note** | The SP preparation records Model A as coherent, Model B as semantically conflicted, and Model C as not decision-ready. That is an observation about the preparation, not a selection. |
| **Effect** | A narrows entitlement to full-basis events; B ties it to each contribution; C defers the rule to a governed policy and is not yet specified. |
| **Record** | Decision: ☐ A ☐ B ☐ C ☐ other: ______  Authority: ______  Date: ______ |

### I004-PQ-2 — UPDATE sub-reading

| Field | Content |
|---|---|
| **Question** | Which reading of UPDATE applies: U-1 quantity-update, U-2 balance-update, or U-3 additive-extension? |
| **Why open** | The corpus records all three and says it does not select among them. D-02 approved UPDATE in conversation but not its sub-reading. |
| **Candidates** | **U-1** restate quantity · **U-2** quantity unchanged, balance moves (routes to GQ-PE-8) · **U-3** original units remain, further units added. |
| **Effect** | U-1 requires a mutable total that the corpus records as OPEN—NOT GOVERNED; U-3 conflicts with an arithmetic reading of the source gloss; U-2 shifts the decision into an unratified track. |
| **Blocks** | GQ-PE-6 directly; GQ-PE-8 partially. |
| **Record** | Decision: ☐ U-1 ☐ U-2 ☐ U-3  Authority: ______  Date: ______ |

### I004-PQ-3 — Quantity basis

| Field | Content |
|---|---|
| **Question** | Is quantity computed incrementally (A), from accumulated contribution (B), or by a governed hybrid (C)? |
| **Why open** | The corpus's own example (1000 + 750 against UV 218.75) yields **7** under A and **8** under B. A/B/C are recorded NOT SELECTED. |
| **Effect** | A exposes the remainder question (PQ-8); B requires cross-version accumulation (PQ-7); C requires a rule the corpus forbids inventing. |
| **Evidence note** | D-03's approved wording says “accumulated contribution”, which matches B's input. That is a conflict to resolve explicitly, not a selection already made. |
| **Blocks** | GQ-PE-6 directly. |
| **Record** | Decision: ☐ A ☐ B ☐ C  Authority: ______  Date: ______ |

### I004-PQ-4 … PQ-11 — register

| ID | Question | Candidates | Blocks | Note |
|---|---|---|---|---|
| `I004-PQ-4` | Overconsumption governance (merge D-04/D-07?) | (a) merge (b) principle + detailed rule (c) defer | GQ-PE-6/8 partial | D-07's clauses appear in D-04; one decision is lower-ambiguity. |
| `I004-PQ-5` | Lift refund/reversal entitlement deferral? | (a) lift now (b) keep deferred (c) reversals only | D-06 | ADR-040 governs recording, not entitlement effect. |
| `I004-PQ-6` | Create a correction event? | (a) new governed event (b) reuse refund/reversal (c) defer | D-05 | ADR-035 §7 cannot be amended; a new decision is required. |
| `I004-PQ-7` | Cross-version accumulation? | (a) version-scoped (b) defined UV crossing rule (c) defer | GQ-PE-6 partial | No single UV applies across versions today. |
| `I004-PQ-8` | Is the remainder proper (R < UV) in accumulated cases? | (a) proper (b) improper, renamed (c) defer | Option A viability | Q-QB-40…42. |
| `I004-PQ-9` | `ABSENT` treatment (SD-017) | (a) preserves entitlement (b) consumes (c) separate admin rule | consumption ratification | Shipped behaviour is (a) without a ratified rule. |
| `I004-PQ-10` | Ratify SD-022/031/033? | (a) as written (b) qualified (c) defer | GQ-PE-8 | Carry-over and transfer semantics. |
| `I004-PQ-11` | Add SD-023 to GQ-PE-8 dependencies? | (a) no (b) yes | GQ-PE-8 indirect | Changes the readiness calculus. |

### I004-UVR-1 … 11 — revaluation (separate queue)

`I-004_UNIT_VALUE_REVALUATION_DECISION_QUEUE.md` holds **UVR-Q1…Q11**, all open,
no decision made. They cover: the definition of revaluation; the remaining
monetary amount; converting a remainder into units; whether a version change
triggers revaluation; double-conversion prevention; version-transition policy;
whether Unit Value version equals Financial Basis version; where a result is
recorded; approval of identifiers UVR-01…03; overconsumption interaction; and
`ABSENT`/failed attempts. **They are not merged into PQ and do not block it.**
They are recorded here by reference so the owner sees the second track.

---

## 4. Cross-cutting owner decisions

### X-DP-01 — Primary-guardian ranking (CONFLICT-G1)

| Field | Content |
|---|---|
| **Question** | May one guardian be ranked above another for display, receipts, and payer selection? |
| **Why open** | Source A requires “one guardian must be Primary” (BR-003) and phone-unique (BR-004); ADR-037 §18 / OD-3 removed `is_primary`, `family_id`, and every ranking. The Student 360 header therefore shows a free-text guardian, and a single-value receipt/payer surface has no defensible choice. |
| **Option A** | Keep OD-3: no ranking; show all linked guardians or a neutral “not recorded” value. |
| **Option B** | Restore a primary flag (reopens OD-3; needs an ADR and a migration). |
| **Option C** | Rank by an explicit relationship/role (for example payer vs. emergency contact), not by “primary”. |
| **Effect** | A closes the false-negative by changing the surface; B reopens a frozen decision; C needs a governed relationship vocabulary. |
| **Unlocks** | P0-4 presentation, P2-1 header, receipt/payer display, possibly F-DP-01. |
| **Analytical note** | The defect is not missing data: it is a single-value surface over a deliberately unranked model. Any option must change either the surface or OD-3; there is no third “fix”. |
| **Record** | Decision: ☐ A ☐ B ☐ C  Authority: ______  Date: ______ |

### X-DP-02 — Future-session attendance and absence

| Field | Content |
|---|---|
| **Question** | May an operator record attendance against a session dated in the future, and what is the business rule for `ABSENT`? |
| **Why open** | `AttendanceWorkspace` fetches up to 100 tenant-wide sessions and can select a future one; `/sessions` has no date or group filter. `ABSENT` is treated as non-consuming in code while SD-017 is OPEN. |
| **Option A** | Block recording against future sessions; `ABSENT` preserves entitlement (current behaviour ratified as-is). |
| **Option B** | Allow with a warning; `ABSENT` preserves entitlement. |
| **Option C** | Allow only on the scheduled date; `ABSENT` consumes (or a separate administrative rule applies). |
| **Effect** | A adds a guard and a test; B adds a warning only; C changes the entitlement effect and therefore depends on `I004-PQ-9`. |
| **Unlocks** | P1-7 closure; attendance rule consistency. |
| **Analytical note** | The future-session question and the `ABSENT` entitlement question are separate. A/B can be implemented as a pilot guard; C's entitlement half cannot be separated from PQ-9. |
| **Record** | Future: ☐ block ☐ warn ☐ date-only · ABSENT: ☐ preserves ☐ consumes ☐ admin rule  Date: ______ |

### X-DP-03 — Canonical roles and the Receptionist question (CPR-D-1)

| Field | Content |
|---|---|
| **Question** | Is a Receptionist (or Director / Financial Officer) role seeded, and which codes does it hold? |
| **Why open** | Only `super_admin`, `School Admin`, and `Teacher` are seeded. `School Admin` already holds the full matrix, so the workflow is operable; the source names other roles without provenance. |
| **Option A** | Keep the three seeded roles; grant codes through the existing role-administration surface when needed. |
| **Option B** | Seed a Receptionist with `enrollments.create/update` (and the minimal set). |
| **Option C** | Seed the full source role set. |
| **Effect** | B/C change seeds and tests; A changes nothing in code and is administratively resolvable today. |
| **Record** | Decision: ☐ A ☐ B ☐ C  Authority: ______  Date: ______ |

### X-DP-04 — Principal → Teacher link (CPR-D-2)

| Field | Content |
|---|---|
| **Question** | How is an Identity principal linked to a Teacher record, and does a Teacher Workspace follow? |
| **Why open** | `identity_users.person_id` exists but is never populated; no Person aggregate; every principal lands on `/dashboard`; `GET /lessons?teacher_id=` has no teacher-facing surface. |
| **Option A** | Populate `person_id` → Teacher and build “my groups / my lessons”. |
| **Option B** | Separate teacher login/identity, no person link. |
| **Option C** | Defer the teacher workspace. |
| **Effect** | A/B need identity and authorization work; C keeps the single dashboard. |
| **Record** | Decision: ☐ A ☐ B ☐ C  Authority: ______  Date: ______ |

### X-DP-05 — Scope dimension and workspace landing (CPR-D-3 / CPR-D-4)

| Field | Content |
|---|---|
| **Question** | Is authorization scoped (school/campus/year/department/group), and is landing role-driven or permission-driven? |
| **Why open** | `PermissionCode` is a flat `family.action` union with no scope; there is one dashboard and no workspace model. |
| **Option A** | Keep flat permissions and one dashboard. |
| **Option B** | Add a scope dimension and scoped enforcement. |
| **Option C** | Keep flat permissions but add a permission-driven landing/workspace. |
| **Effect** | B changes the permission model and every authorization check; C changes navigation only. |
| **Record** | Scope: ☐ flat ☐ scoped · Landing: ☐ single ☐ workspace  Date: ______ |

### X-DP-06 — Pilot IA, labels, 404, forms, test data

| Field | Content |
|---|---|
| **Question** | Resolve the remaining pilot presentation decisions in one sitting. |
| **Sub-questions** | (1) Student 360 guardian header — depends on X-DP-01. (2) Seven student-creation entry points and divergent labels — keep, merge, or relabel? (3) Unknown route — redirect to dashboard or show a not-found surface? (4) Operational Forms — add a navigation entry, or keep it link-only? (5) Wizard step set — keep the Finance step in the administrative wizard, or remove it? (6) Test debris visible in lists — delete, archive, or leave? |
| **Effect** | (3), (4), (5) are frontend changes; (6) is a data action with no code; (1) is blocked on X-DP-01. |
| **Record** | 1: ______ 2: ______ 3: ______ 4: ______ 5: ______ 6: ______  Date: ______ |

### X-DP-07 — Data hygiene (P0C-D-1/4/6/7/8)

| Field | Content |
|---|---|
| **Question** | Which data and metadata corrections are authorized? |
| **Items** | **D-1** assign Subjects to the existing Programs (operator data entry; `subject_id` is nullable by design). **D-4** expose `resource_type`/`cefr` on the Books API (API change). **D-6** re-anchor or archive the five groups on inactive `MATH`/`PRG-B1`; correct `G-ENG1` (data). **D-7** book product code naming policy (business rule). **D-8** ADR-031 §9 vocabulary amendment to name `subject_id` (documentation/governance). |
| **Not in this sheet** | **D-5** FK/guard hardening is a schema change → separate authorization, and ADR-043 prohibits it in the pilot. |
| **Record** | D-1 ☐ · D-4 ☐ · D-6 ☐ · D-7 ☐ · D-8 ☐  Date: ______ |

### X-DP-08 — Scheduling demand

| Field | Content |
|---|---|
| **Question** | Is there documented business demand that justifies opening Scheduling Phase-0 Discovery? |
| **Why open** | `BCMP-013` is reserved and NOT AUTHORIZED. `backend/app/domains/scheduling` is a dormant island (32 files, 708 lines, no consumers, no tables, no wiring). `/schedule` is a read-only view over Teaching lessons, not the Scheduling BC. |
| **Option A** | No documented demand → keep HOLD; correct the record only. |
| **Option B** | Documented demand exists → request a Board exception for **Phase-0 Discovery only** (GO/STOP), no implementation. |
| **Option C** | Demand exists and includes entitlement/session semantics → Discovery must wait for `I004-PQ-1`. |
| **Effect** | B can start a discovery, not a build; C sequences it behind the entitlement root. |
| **Does not authorize** | BCMP-013, tables, APIs, or code. |
| **Record** | Decision: ☐ A ☐ B ☐ C  Demand reference: ______  Date: ______ |

---

## 5. Not in this pack — and not authorized by it

| Item | Status | Why excluded |
|---|---|---|
| TD-07-A G1 (`B-01…B-07`, `D-07-01…09`) | Board track, NOT COMPLETE | Technical closure, not an owner business choice. |
| TD-07-A G2 / `groups.price` / `GroupPriceSet` | NOT APPROVED | Depends on F-DP-03 and G1. |
| Book Sales / Pricing / Inventory | NOT AUTHORIZED | Depends on F-DP-04/F-DP-05 and ADR-044 Q-B1/Q-B4/Q-B8. |
| Finance v1.1 business model / Finance v1.2 “residuals” | NOT RATIFIED / NOT AUTHORIZED | The name is ambiguous; see reconciliation §12.2. |
| `PaymentRecordedConsumer` | Do not activate | Hardcoded 8; depends on F-DP-06 and PQ-1. |
| ADR-045 T6/T7, Payroll, analytics, Workflow | NOT AUTHORIZED | Separate capability decisions. |
| Scheduling BCMP-013 | RESERVED, NOT AUTHORIZED | X-DP-08 only. |
| Schema/migrations/permissions | NONE | Every option above would need its own act. |
| Operations Center (CPR-D-5 / GOV-07) | Owner-only, explicitly withheld | Not requested by this pack. |

---

## 6. Decision record template

```
Decision ID:            F-DP-__ / I004-PQ-__ / X-DP-__
Question (verbatim):
Selected option:
Scope limit (what this does NOT cover):
Decision authority:
Date:
Signature / record reference:
Dependencies acknowledged:
Implementation authorization:   NOT GRANTED (default)   /   separate act: ______
```

**A decision recorded here is a business decision, not a technical design and
not an implementation authorization.** Any code, schema, migration, permission,
API, or UI change requires a separate act under the applicable governance.

---

## 7. Source index

| Source | Used for |
|---|---|
| `governance/FINANCE-BUSINESS-TRUTH-RECONCILIATION-V1.1.md` | BTR-001…020, B1–B6, target V1.1 |
| `verification/FINANCE-BOOKS-OWNER-DECISION-GATE.md` | six book decisions, current books capability |
| `backend/governance/FAMILY_LEVEL_FINANCIAL_RESPONSIBILITY_GOVERNANCE_DECISION_PROPOSAL_DRAFT.md` | five analytical selections (not ratified) |
| `backend/governance/I-004_PROJECT_OWNER_DECISION_QUEUE.md` | PQ-1…PQ-11 |
| `backend/governance/I-004_UNIT_VALUE_REVALUATION_DECISION_QUEUE.md` | UVR-Q1…Q11 |
| `backend/governance/I-004_DECISION_0.md` | Path B selected 2026-09-20; implementation not granted |
| `backend/governance/I-004_CONVERSATION_APPROVED_DECISIONS_REGISTER.md` | D-01…D-07 not ratified |
| `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | ND-1…ND-24, the 8-lesson clarification |
| `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | Enrollment owns entitlement |
| `verification/CURRENT-PILOT-REASSESSMENT.md` | CPR-D-1…D-5 |
| `verification/P0-CORE-COMPLETION-AUDIT.md` | P0C-D-1…D-8 |
| `verification/PA-01-ACCEPTANCE-DELTA-2026-12-04.md` | P2-1/2/6/7/8/9, P1-7 |
| `verification/PROJECT-STATE-RECONCILIATION-2026-12-04.md` | record corrections, scheduling island, push state |
| `governance/TD-07-A-FINALIZATION.md` | G1 `B-01…B-07`, `D-07-01…09` |

---

**End of pack. No decision, ratification, approval, technical design, or
implementation authorization is implied. The only authoritative record of a
decision is a signed decision instrument.**
