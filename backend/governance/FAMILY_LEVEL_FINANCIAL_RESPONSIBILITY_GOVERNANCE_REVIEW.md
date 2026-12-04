# Family-Level Financial Responsibility & Unallocated Family Credit — Governance Review

## 1. Document Control

| Field | Value |
|---|---|
| Document Type | Governance Review — documentation of Project Owner business direction |
| Title | Family-Level Financial Responsibility & Unallocated Family Credit |
| Status | **GOVERNANCE REVIEW — NOT A RATIFIED DECISION — NOT REGISTERED — NO GOVERNANCE DECISION ID** |
| Created | 2026-10-31 |
| Revision | 1.0 |
| Authorization for this document | Project Owner approval to document the family-level financial responsibility direction and the treatment of unallocated family credit. This approval covers **creation of this single review document only**. |
| Decision Authority (for any future decision) | Project Owner — Operative Architecture Authority (`backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md`, RATIFIED / ESTABLISHED 2026-09-15) |
| Ratification | **NOT RATIFIED.** This document ratifies nothing. |
| Technical Design | **NOT AUTHORIZED** |
| Implementation | **NOT AUTHORIZED** |

**This document is a governance review.** It records an existing governance baseline, documents a Project Owner business direction, distinguishes related concepts and preserves open questions. It does not modify any existing governance artifact, ADR, decision record, dependency map, register, project status file, architecture document, source code, test, schema, migration, API or UI.

**Statement classes used in this document**

| Class | Meaning |
|---|---|
| **SOURCE** | A fact stated in a cited repository source. The source's own authority status is given alongside it. |
| **PO DIRECTION** | The Project Owner business direction recorded in §5. Documented, not formally ratified. |
| **ANALYSIS** | An observation made by this review. It carries no decision authority. |
| **OPEN** | An unresolved question. No source answers it, and this review does not answer it. |

---

## 2. Purpose and Scope

**2.1 Purpose.** To document, accurately and without extension:
- the existing governance baseline for family-level financial responsibility (SD-036 to SD-040 and related sources);
- the Project Owner business direction on family payments received without an identified child or obligation (§5);
- the distinction between Family-Level Unallocated Credit, Payment Allocation and Monetary Remainder (§6);
- the open governance questions this direction raises (§9).

**2.2 In scope.** Business-level meaning only: what the direction says, which existing rules it touches, and which questions remain open.

**2.3 Out of scope.** Everything listed in §11, including ratification, technical design, data models, ledger posting schemes and implementation.

---

## 3. Source and Authority Register

All paths were verified to exist at the time of writing. "Status stated in the source" is quoted from the source itself.

**3.1 Sources in this repository (`edunova-erp`)**

| # | Source | Sections used | Status stated in the source | Use in this review |
|---|---|---|---|---|
| S1 | `governance/STUDY_DUES_BUSINESS_TRUTH.md` | §1, §7 (SD-010), §17 (SD-036, SD-037, SD-038), §18 (SD-039, SD-040), §20, §21, §24 | Document: "PROPOSED → PENDING BOARD RATIFICATION". Per-rule Formal Governance status recorded in the document (RATIFIED / DEFERRED etc.) | Baseline wording and status of SD-036 to SD-040 and SD-010 |
| S2 | `docs/architecture/adr/ADR-037-students-domain-modernization.md` | §18 (Amendment A1), §18.2, §18.7 | "APPROVED → FROZEN"; Amendment A1 2026-08-24 (ADR_INDEX) | Authority for SD-036 / SD-037; "no financial surface" ruling; E-14 / OD-8; family billing NOT_DECIDED |
| S3 | `docs/architecture/adr/ADR-035-finance-domain-modernization.md` | §3, §4, §11 | "APPROVED → FROZEN" | Finance owns monetary truth; historical rejection of BillingAccount, PaymentAllocation and ledger vocabulary |
| S4 | `backend/governance/EDUNOVA_GENERIC_FINANCIAL_ENTITLEMENT_CONFIGURATION_GOVERNANCE_REVIEW.md` | §1.4, §3.3, §3.7, §4.1, §4.2, §4.4, §4.6 | "GOVERNANCE REVIEW — REQUIRES PROJECT OWNER DECISION" | Its classification of BillingAccount, Payment, PaymentAllocation, LedgerEntry and Ledger SSoT as "[A] RATIFIED" (citing FIN-001/FIN-002/FIN-003) |
| S5 | `backend/governance/I-004_GDEC_RATIFICATION_DECISION.md` | §7 | "RATIFIED" | Preserves "Finance owns monetary truth", "BillingAccount is Finance aggregate root", "Ledger is SSoT", "Study Contract belongs to Enrollment" |
| S6 | `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | §3, §4 | "RATIFIED — ARCHITECTURE BOARD APPROVED" (2026-09-14) | Enrollment owns Lesson Entitlement; Finance owns monetary truth; Billing Account DEFERRED |
| S7 | `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | §4.3, §4.4 | "RATIFIED — ARCHITECTURE BOARD APPROVED" (2026-09-14) | Finance establishes the authoritative financial basis; Enrollment determines entitlement |
| S8 | `backend/governance/I-004_SD026-D_DECISION_RECORD.md` | §6.3, §7.1, §9 | "DECIDED — FIVE DECISIONS RECORDED" | SD-026-D-3 allocation-driven evaluation; no undifferentiated aggregate of student or family payments; complete Payment Allocation policy NOT DECIDED |
| S9 | `backend/governance/I-004_GQ_PE1_DECISION_RECORD.md` | §9.4, §16, §16.1, N-20 | "RATIFIED / DECIDED BY PROJECT OWNER" | PC-DEC-3 formula; Monetary Remainder definition; remainder storage/ownership not decided |
| S10 | `backend/governance/I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_RECORD.md` | header, §2 | "DECIDED / RATIFIED BY PROJECT OWNER" (2026-10-08) | Identity Anchor D — ENROLLMENT / SUBJECT |
| S11 | `governance/STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md` | §1, §3.1, §5, §14.2, §16, §19, §23 | "BOARD-READY DECISION PROPOSAL — PENDING ARCHITECTURE BOARD APPROVAL"; §23 states "Integration Contract Governance has NOT been approved." | Billing Account and Payment Allocation DEFERRED (rows 16–17); SD-036 / SD-037 listed as RATIFIED |
| S12 | `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` | header, §9, §12 | "RATIFIED / ESTABLISHED" | Current authority for "Integration Contract Governance — APPROVED — Preserved — not reopened" (§4.4); "ADR-035 (Finance Monetary Truth) — FROZEN — Preserved — not reopened" (§4.3) |
| S13 | `governance/STUDY_DUES_INTEGRATION_CONTRACT_GOVERNANCE_ANALYSIS.md` | header | "BOARD-READY ANALYSIS — PENDING INTEGRATION GOVERNANCE DECISION" | Context only |
| S14 | `governance/STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` | §10.2 | "BOARD-READY ANALYSIS — PENDING GOVERNANCE DECISION" | Acknowledges that family-level billing affects Finance → Enrollment fact identification; not solved |
| S15 | `verification/EDUNOVA_PRODUCT_TRUTH_V4.md` | §12 | "Canonical Product Truth reconstruction … Not a plan, not an ADR, not a governance ruling." | Original product vision: Family / Billing Account payer; single payment allocated across siblings; CONFLICT-F1 |
| S16 | `backend/governance/I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` | §16.2 | "GOVERNANCE DECISION PREPARATION — PRE-DECISION" | States the quantity input is the allocated fact for the relevant Financial Basis, "not a student-level or family-level total" (PROPOSAL) |
| S17 | `backend/governance/I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` | E2 | "GOVERNANCE SEMANTIC CHECK — PRE-DECISION" | Uses "unallocated financial fact" in a different sense (see §6.5) |
| S18 | `ADR_INDEX.md` | ADR-035, ADR-037, ADR-040, ADR-046, ADR-047 rows | Index | Status cross-check |
| S19 | `docs/architecture/adr/ADR-040-finance-v1-1-refunds.md` | header | "APPROVED → FROZEN — 2026-08-10"; implementation "NOT AUTHORIZED" | Refund recording within Accounts Receivable (context for §9 question 6 only) |
| S20 | `backend/governance/I-004_GDEC_AFFECTED_ARTIFACT_ALIGNMENT_REVIEW.md` | ADR-035 rows | "REVIEW COMPLETE — ALIGNMENT ACTIONS IDENTIFIED" (created 2026-09-19) | Records ADR-035 as "FROZEN — superseded for aggregate structure by FIN-001/FIN-002; other principles preserved" (§4.3) |

**3.2 Sources outside this repository**

The Finance blueprint documents cited by S4 and S5 as FIN-001 / FIN-002 are **not in the `edunova-erp` repository**. They were found in the sibling directory `../edunova-blueprint/` and inspected read-only.

| # | Source (relative to `edunova-erp`) | Status stated in the source | Use in this review |
|---|---|---|---|
| B1 | `../edunova-blueprint/tasks/FIN-001.md` and `../edunova-blueprint/docs/finance/FINANCE_ARCHITECTURE_REVIEW.md` | FIN-001 task: "COMPLETED WITH CORRECTIONS" | BillingAccount as aggregate root; Ledger as Single Source of Truth |
| B2 | `../edunova-blueprint/tasks/FIN-002.md` and `../edunova-blueprint/docs/finance/FINANCE_DOMAIN_SPEC.md` | FIN-002 task: "COMPLETED"; FINANCE_DOMAIN_SPEC listed as "Frozen" | §3.1 Finance-owned terms (incl. "Credit"); §4.1 BillingAccount ownership, balance derivation, INV-FIN-01, INV-FIN-03 |
| B3 | `../edunova-blueprint/docs/finance/FINANCE_BUSINESS_DISCOVERY.md` (FIN-000) | Frozen per B1 pre-review note | BR-FIN-022 to BR-FIN-024 (credit and credit-transfer rules) |

**3.3 Not verified**

| Item | Result |
|---|---|
| An authoritative decision record establishing how ADR-035's aggregate-structure position was superseded | **NOT FOUND.** The "superseded for aggregate structure" characterization appears only in S4 and S20. No decision record establishes a supersession event or date (authority/provenance limitation, §4.3). The chronological order itself is supported by the dates in the records. |
| A source governing management roles, permissions or approval controls for allocating family credit | **NOT FOUND** (§7.3, §9) |
| A source that defines "unallocated family credit" as a governed concept | **NOT FOUND.** The term is introduced in this review only to describe the PO DIRECTION (§6.1). |

---

## 4. Existing Governance Baseline

**4.1 Existing ratified rules (SOURCE, S1 §17; authority S2).** Wording reproduced from S1. Scope and meaning are not extended or reinterpreted.

| ID | Rule (S1 wording) | Business Truth | Formal Governance |
|---|---|---|---|
| SD-036 | *"Student ≠ Payer. The student is the learner, not the financial customer. The student is not automatically the payer."* | CONFIRMED | **RATIFIED** — ADR-037, OD-8 |
| SD-037 | *"Guardian ≠ Billing Account. The guardian is an academic/communication contact, not a financial entity. Guardian and Billing Account must not be treated as the same concept."* | CONFIRMED | **RATIFIED** — ADR-037 |

**4.2 Existing deferred rules (SOURCE, S1 §17, §18, §24).**

| ID | Rule (S1 wording) | Business Truth | Formal Governance |
|---|---|---|---|
| SD-038 | *"Billing Account Covers Multiple Students. A single Billing Account / Family Account may be financially responsible for multiple students (siblings)."* | CONFIRMED | **DEFERRED** |
| SD-039 | *"Family Financial Responsibility. A family may have multiple children studying different subjects at different levels. The Billing Account covers all of them."* | CONFIRMED | **DEFERRED** |
| SD-040 | *"Single Payment May Cover Multiple Children. A single payment may be allocated across obligations for multiple children."* | CONFIRMED | **DEFERRED** |
| SD-010 | *"Payment May Cover Multiple Obligations. A single payment may cover obligations for multiple children (siblings) under the same Billing Account."* | CONFIRMED | **DEFERRED** |

S1 §24 lists SD-010, SD-038, SD-039 and SD-040 as "confirmed business truth but … intentionally deferred for V1 implementation". SD-010 is included here because it covers the same subject. Its status is not changed.

**4.3 Finance baseline (SOURCE).** The current Finance baseline is the one preserved by the latest authoritative record, G-DEC (S5 §7, RATIFIED, 2026-09-19). The governance chronology behind it is set out after the table.

| Statement | Source and authority |
|---|---|
| Finance owns monetary truth | S3 (FROZEN); S5 §7 (RATIFIED, "PRESERVED"); S6 (RATIFIED) |
| BillingAccount is a Finance aggregate root | S5 §7 (RATIFIED, "PRESERVED", citing FIN-001/FIN-002/FIN-003); S4 §4.1 classifies it "[A] RATIFIED" |
| BillingAccount owns Payment, PaymentAllocation and LedgerEntry | S4 §4.2 classifies each "[A] RATIFIED"; B2 §4.1 |
| Ledger is the Single Source of Truth; balances are derived | S5 §7 ("Ledger is SSoT", PRESERVED); S4 §4.4; B2 §4.1 "Balance Derivation (Ledger SSoT Rule)" |
| BillingAccount MUST NOT store `current_balance`, `outstanding_balance` or `available_credit` | S4 §3.3, §4.4; B2 §4.1 (INV-FIN-01) |
| PaymentAllocation total must not exceed Payment.amount | B2 §4.1 (INV-FIN-03) |
| Study Contract belongs to Enrollment; Finance consumes a reference only | S5 §7; S4 §4.6 |
| Finance allocation is monetary truth; Enrollment evaluates the contribution allocated by Finance to the relevant Financial Basis, and does not use *"an undifferentiated aggregate of student or family payments"* | S8 §6.3, §7.1 (DECIDED) |
| Complete Payment Allocation policy | S8 §9: "NOT DECIDED — SD-026-D-3 establishes allocation-driven principle only" |

**Finance governance chronology (SOURCE).** Three stages are distinguished, in date order. The dates are source facts; each stage keeps its own authority classification.

| Stage | Source and authority | What it records |
|---|---|---|
| 1. FIN-001 / FIN-002 Finance blueprint (2026-07-28) | B1 — FIN-001 "COMPLETED WITH CORRECTIONS"; B2 — FIN-002 "COMPLETED", FINANCE_DOMAIN_SPEC "Frozen"; both task records dated 2026-07-28 | Establishes BillingAccount (and CashSession) as aggregate roots, the Ledger as Single Source of Truth, and derived balances. |
| 2. ADR-035 frozen position (2026-08-04) | S3 — "APPROVED → FROZEN", dated 2026-08-04 | Records a frozen position: §3, §4 and §11 rejected BillingAccount, PaymentAllocation, LedgerEntry and the general ledger for V1, and ratified Finance = Accounts Receivable. |
| 3. G-DEC ratification and current baseline (2026-09-19) | S5 §7 — "RATIFIED", 2026-09-19 | Lists as "Preserved Ratified Decisions": Finance owns monetary truth; BillingAccount is Finance aggregate root; CashSession is Finance aggregate root; Ledger is SSoT; Study Contract belongs to Enrollment (sources cited there: FIN-001/FIN-002/FIN-003). S5 records "No frozen Finance baseline was reopened ✅ VERIFIED — BillingAccount/CashSession/Ledger unchanged". |

FIN-001 / FIN-002 therefore predate ADR-035 according to the dates in the available records. This review does not describe them as a correction made after ADR-035.

**How the stages relate (SOURCE, attributed).**
- S4 (§1.2, §1.3, §3.2, §3.7; "GOVERNANCE REVIEW — REQUIRES PROJECT OWNER DECISION") classifies ADR-035's aggregate structure as *"[H] SUPERSEDED for aggregate structure"* by FIN-001/FIN-002, including the rejection of BillingAccount, PaymentAllocation, LedgerEntry and the general ledger. It records that ADR-035's other principles (*"Finance owns monetary truth, AR-only scope, single-writer principle"*) remain valid. S4 §1.3 lists FIN-001 after ADR-035 in its chain; the dates above show the reverse order.
- S20 (G-DEC affected-artifact alignment review, "REVIEW COMPLETE — ALIGNMENT ACTIONS IDENTIFIED") records ADR-035 as *"FROZEN — superseded for aggregate structure by FIN-001/FIN-002; other principles preserved"*.
- S12 §9 (RATIFIED / ESTABLISHED) lists *"ADR-035 (Finance Monetary Truth) | FROZEN | Preserved — not reopened"*.
- On the basis of S4 and S20, ADR-035's rejection of BillingAccount, PaymentAllocation and the Ledger is recorded here as a **historical position**, not as a current architecture conflict. The "superseded" characterization belongs to those two reviews; it is not presented here as a separately ratified decision. The current baseline is the one G-DEC preserves.

**What G-DEC does and does not state (ANALYSIS).** S5 §7 preserves the five items listed above. It does not itself use the word "superseded", name ADR-035, or explain the historical relationship between ADR-035 and FIN-001 / FIN-002. It does not separately list Payment, PaymentAllocation or LedgerEntry ownership; those classifications come from S4 §4.2 and B2 §4.1, as shown in the table above. This review does not extend G-DEC beyond its text.

**Authority / provenance limitation.** No authoritative decision record was found that establishes the governance mechanism by which ADR-035's aggregate-structure position became superseded. The characterization rests on S4 and S20, and the resulting baseline is preserved by S5. This review does not invent a supersession event or date.

**Related records on family-level billing (SOURCE).** These concern the deferred family and allocation rules, not the Finance aggregate baseline:
- S2 (ADR-037 Amendment A1, 2026-08-24) §18.7 states that the party model ships with *"no payer field, no family invoice and no discount hook"*, *"No `payment_allocations`"*, and *"No `family_account`, `household`, `family_id`, or a balance on a guardian"*. It records the legal-guardian / financial-payer distinction as *"E-14, held open by OD-8"* and states that *"Family billing therefore remains NOT_DECIDED"*.
- S11 §14.2 and S6 record Billing Account and Payment Allocation as DEFERRED (SD-038, SD-040).
- S15 §12 records the family payer model and sibling allocation as `SUPERSEDED` for V1 → `FUTURE` (CONFLICT-F1).

This review preserves the Finance ownership required by the Project Owner (§7.1). It does not decide the deferred family-level rules.

**4.4 Integration Contract Governance (SOURCE).** Current status: **Integration Contract Governance — APPROVED.**
- **Authority:** S12, `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` ("RATIFIED / ESTABLISHED", effective 2026-09-15). §9 lists *"Integration Contract Governance | APPROVED | Preserved — not reopened"*, and §12 lists *"Modification to Integration Contract Governance | NOT PERMITTED (APPROVED)"*.
- **Historical proposal:** S11 (dated 2026-09-14) is the earlier proposal. Its pending wording (*"PENDING ARCHITECTURE BOARD APPROVAL"*; §23 *"Integration Contract Governance has NOT been approved"*) is historical and was superseded by S12's later record of the status as APPROVED. S11 is cited in this review for its content, such as rows 16–17 (Billing Account, Payment Allocation — **DEFER**, preserved as-is), which are consistent with S1.
- **Authorization boundary:** the APPROVED status does not authorize Technical Design or Implementation. Both remain NOT AUTHORIZED (S12 header: "Implementation Authorization: NOT GRANTED by this document"; S11 §19 item 26).

**4.5 Other ratified items touched by this review (SOURCE).**

| Item | Source | Status |
|---|---|---|
| ADR-046 — Enrollment owns Lesson Entitlement and its lifecycle; Finance remains authoritative for monetary truth | S6 | RATIFIED — ARCHITECTURE BOARD APPROVED |
| ADR-047 — Finance establishes the authoritative financial basis; payment amount confirms the basis and does not derive session count (C1) | S7 §4.3 | RATIFIED — ARCHITECTURE BOARD APPROVED |
| Identity Anchor D — ENROLLMENT / SUBJECT | S10 | DECIDED / RATIFIED BY PROJECT OWNER |
| PC-DEC-3 — floor with Monetary Remainder | S9 §16 | RATIFIED — UNCHANGED |

---

## 5. Project Owner Business Direction

**5.1 Classification:** `PROJECT OWNER BUSINESS DIRECTION — DOCUMENTED, NOT FORMALLY RATIFIED`

**5.2 Direction (verbatim):**

> "When a family payment is received without identifying a child or a specific financial obligation, the entire amount remains general family-level credit until management decides its allocation."

**5.3 Meaning of the direction, as stated by the Project Owner:**
1. The payment is recorded in the family-level financial account.
2. The entire amount remains unallocated family credit.
3. No student receives automatic allocation.
4. Management decides later which child or children receive an allocation.
5. A partial allocation may leave the remaining amount as general family credit.

**5.4 What this classification means.**
- The direction is recorded as business direction from the Project Owner. It is **not** an approved architecture decision, not a ratified governance rule and not a registered decision.
- It does **not** ratify, confirm or change the status of SD-038, SD-039 or SD-040. They remain DEFERRED (§4.2).
- It does **not** extend or reinterpret SD-036 or SD-037.
- It carries no governance decision ID.
- Any formal ratification would require a separate, explicitly authorized governance act.

**5.5 Analytical observations on the direction (ANALYSIS).**
- **Dependence on deferred concepts.** Item 1 refers to a "family-level financial account". The concept of a Billing Account / Family Account covering several students is SD-038, and family financial responsibility is SD-039; both are DEFERRED. The direction therefore describes business intent within concepts whose formal governance is pending. Documenting it does not lift that deferral.
- **Consistency with SD-037.** The family-level financial account in the direction is a financial concept. Under SD-037 it must not be treated as the guardian. Nothing in the direction says otherwise.
- **Consistency with SD-026-D-3.** The direction keeps an unidentified payment unallocated until management decides. S8 §6.3 has Enrollment evaluate only what Finance has allocated to a Financial Basis, and never an undifferentiated aggregate of family payments. The two statements do not conflict. This is an observation, not a ruling on either.
- **Relation to the FIN-002 "Credit" term.** B2 §3.1 defines Credit as *"A positive balance on a BillingAccount, created by overpayment or refund retained on account."* An unidentified family payment is neither of those sources by definition. Whether unallocated family credit is the same concept as B2's "Credit", a kind of it, or a distinct concept is **OPEN** (§9.7).
- **Item 5 and §9 question 2.** Item 5 states that a partial allocation *may* leave a remainder as general family credit. This review records that statement as part of the PO DIRECTION. It does not convert it into a ratified rule permitting partial allocation; §9 question 2 stays OPEN as a matter of formal governance.

---

## 6. Conceptual Definitions and Distinctions

**6.1 Family-Level Unallocated Credit (term used by this review to describe the PO DIRECTION).**
Money recorded in the family financial account that has not yet been allocated to a specific student obligation.
- It is a monetary amount within Finance's monetary truth (§7.1).
- It is not attributed to any student, enrollment, subject or Financial Basis.
- It is not a governed concept in any existing source (§3.3). The term is descriptive only.

**6.2 Payment Allocation (SOURCE: B2 §3.1; S4 §4.2; S8 §6.3).**
A financial allocation associating an amount with a particular obligation. B2 defines PaymentAllocation as *"Distribution of a Payment across specific PaymentRequests. Links payments to their targets."* S8 §6.3 states *"Finance allocation remains monetary truth"*. Payment Allocation is Finance-owned. The formal governance of allocation across siblings is DEFERRED (SD-040; S11 row 17).

**6.3 Monetary Remainder (SOURCE: S9 §9.4, §16.1 — RATIFIED).**
An Enrollment computation result governed by PC-DEC-3 after complete entitlement units are extracted:

```
Calculated Entitlement Quantity = floor(Financial Contribution / Unit Value)
Monetary Remainder              = Financial Contribution − (Complete Units × Unit Value)
```

S9 §9.4 defines it as *"Computation output of PC-DEC-3 — a residue arising where complete units are extracted"*. Its storage and ownership are not decided (S9 N-20; S8 §9).

**6.4 The distinction.**

> **Family-Level Unallocated Credit is NOT Monetary Remainder.**

| Aspect | Family-Level Unallocated Credit | Monetary Remainder |
|---|---|---|
| What it is | Money not yet allocated to any obligation | Residue of a PC-DEC-3 calculation |
| Where it arises | When a family payment is received without an identified child or obligation (PO DIRECTION) | When PC-DEC-3 is applied to a Financial Contribution and complete units are extracted |
| Domain | Finance (monetary truth) | Enrollment computation result |
| Precondition | No allocation has occurred | A Financial Contribution exists for a Financial Basis and has been calculated |
| Governing source | PO DIRECTION (documented, not ratified); SD-038 to SD-040 DEFERRED | PC-DEC-3 (RATIFIED) |

This review does not combine, aggregate or equate the two concepts. The open Monetary Remainder Aggregation questions (GQ-IA-25; `backend/governance/MONETARY_REMAINDER_AGGREGATION_DECISION_RECORD_DRAFT.md`, DRAFT) concern Monetary Remainders only and are not reopened or affected here.

**6.5 Unallocated credit is not an Enrollment Financial Contribution by default.**
- An amount does **not** become an Enrollment Financial Contribution merely because it exists as unallocated family credit.
- Under S8 §6.3 (DECIDED), Enrollment evaluates *"the financial contribution allocated by Finance to the relevant Financial Basis"*. S16 §16.2 (PROPOSAL) likewise describes the quantity input as the allocated fact for the relevant Financial Basis, *"not a student-level or family-level total"*.
- The later allocation, and the governance applicable to it, determine the relevant financial fact. This review does not decide when or how an allocation produces a Financial Contribution.
- **Terminology note (ANALYSIS).** S17 (E2) says a sub-threshold contribution *"persists as unallocated financial fact"*. There "unallocated" refers to a contribution that produced no entitlement. It does not refer to family credit that has not been allocated to an obligation. The two uses should not be read as the same concept.

---

## 7. Finance / Enrollment / Management Ownership Boundaries

No bounded context is created and no aggregate ownership is changed.

**7.1 Finance (SOURCE: S3, S5 §7, S6, S8 §7.1; S4 §4.1–§4.4; B2 §4.1).**
- Owns monetary truth.
- Owns BillingAccount and its governed financial records.
- Owns Payment, PaymentAllocation and LedgerEntry.
- Maintains financial traceability.
- The Ledger remains the Single Source of Truth.
- Balances are derived. This review proposes no persisted balance fields such as `current_balance`, `outstanding_balance` or `available_credit`; B2 INV-FIN-01 forbids storing them.
- ADR-035's rejection of BillingAccount, PaymentAllocation and the Ledger is recorded in §4.3 as a historical position; the current baseline is the one G-DEC preserves.

**7.2 Enrollment (SOURCE: S6, S7, S8 §6.3, S5 §7).**
- Owns Study Contract and Lesson Entitlement.
- Evaluates qualifying financial contributions under applicable entitlement governance.
- Does not own the family's general monetary balance.
- Does not evaluate an undifferentiated aggregate of student or family payments (S8 §6.3).

**7.3 Management (PO DIRECTION; otherwise OPEN).**
- Makes the later allocation decision (PO DIRECTION, §5.3 item 4).
- No authoritative source governs which roles, permissions, approval controls or audit requirements apply to this allocation decision. These remain **OPEN** (§9 questions 1 and 5).
- Related but non-governing material, cited for context only: B3 BR-FIN-024 (FIN-000) *"Credit transfers require administrator authorization"*; B2 §4.1 records an `authorized_by` attribute on Refund, CreditTransfer and FinancialDiscount. Neither addresses the allocation of unallocated family credit.

---

## 8. Illustrative Non-Normative Scenario

**NON-NORMATIVE.** The amounts are illustrative examples in the sense of S1 §1 ([C] MAS-specific business examples). This scenario illustrates the PO DIRECTION only. It does not establish a data model, algorithm, ledger posting scheme or implementation mechanism.

A family pays 7,000 DA without identifying a beneficiary.

**Initial state**

| Item | Amount |
|---|---|
| Payment recorded | 7,000 DA |
| General unallocated family credit | 7,000 DA |
| Student-specific allocation | none |

**After a later management decision**

| Item | Amount |
|---|---|
| Student A allocation | 3,500 DA |
| Student B allocation | 2,500 DA |
| Remaining general family credit | 1,000 DA |

Arithmetic check: 3,500 + 2,500 + 1,000 = 7,000 DA. The total allocated (6,000 DA) does not exceed the payment, consistent with B2 INV-FIN-03.

What the scenario does **not** show:
- which obligations of Student A and Student B receive the allocations;
- whether, when or how any allocated amount is evaluated by Enrollment as a Financial Contribution, or whether any entitlement or Monetary Remainder results;
- any treatment of the remaining 1,000 DA beyond its remaining general family credit;
- who authorizes the allocation, or what evidence is recorded.

---

## 9. Open Governance Questions

Each question is preserved as **OPEN**. Related sources are cited where they exist, with their authority. None of them answers the question for unallocated family credit.

| # | Question | Related sources (authority) | Status |
|---|---|---|---|
| 1 | Which management roles may authorize or execute allocations? | B3 BR-FIN-024 concerns credit transfers only (FIN-000 business discovery). No source governs allocation of family credit. | **OPEN** |
| 2 | Can an allocation be partial? | The PO DIRECTION (§5.3 item 5) states that a partial allocation may leave a remainder as family credit. B2 INV-FIN-03 limits total allocation to the payment amount but does not govern family credit. SD-040 is DEFERRED. | **OPEN** for formal governance; PO DIRECTION documented |
| 3 | Can one payment be allocated across multiple students and multiple obligations? | SD-040 and SD-010 (DEFERRED); B2 §3.1 PaymentAllocation "across specific PaymentRequests"; S15 §12 (product vision, not a ruling) | **OPEN** |
| 4 | Can an allocation be reversed, corrected, or transferred to another student's obligation? | B2 §4.1 `transfer_credit()` concerns transfer between BillingAccounts; B3 BR-FIN-023 concerns transfer between enrollments on group change; S11 §14.2 records payment reversal → entitlement effect as DEFERRED. None governs reallocation of family credit. | **OPEN** |
| 5 | What approval evidence and audit trail are required? | No governing source | **OPEN** |
| 6 | How should refunds be treated after partial allocation? | S19 ADR-040 (APPROVED → FROZEN) governs refund recording in AR; S11 §14.1 records refund → entitlement effect as DEFERRED (SD-026-D). Neither addresses refunds of unallocated family credit after partial allocation. | **OPEN** |
| 7 | How should the financial records distinguish unallocated family credit from allocated amounts? | Ledger SSoT and derived balances (S5 §7; B2 §4.1) constrain any answer but do not provide one. Whether this credit is the B2 "Credit" concept is also open (§5.5). | **OPEN** |
| 8 | What happens when the family has multiple Billing Accounts or changes its responsible payer? | SD-038 / SD-039 (DEFERRED); S2 §18.7: legal-guardian / financial-payer distinction "E-14, held open by OD-8"; family billing "NOT_DECIDED"; S14 §10.2 acknowledges the issue without solving it | **OPEN** |

---

## 10. Impact and Status Preservation Matrix

| Item | Status before this review | Treatment by this review |
|---|---|---|
| SD-036 | RATIFIED | RATIFIED — unchanged |
| SD-037 | RATIFIED | RATIFIED — unchanged |
| SD-038 | DEFERRED | DEFERRED — unchanged |
| SD-039 | DEFERRED | DEFERRED — unchanged |
| SD-040 | DEFERRED | DEFERRED — unchanged |
| SD-010 | DEFERRED | DEFERRED — unchanged |
| PC-DEC-3 | RATIFIED | Unchanged |
| Identity Anchor D — ENROLLMENT / SUBJECT | RATIFIED | RATIFIED — unchanged |
| ADR-046 | RATIFIED | RATIFIED — unchanged |
| ADR-047 | RATIFIED | RATIFIED — unchanged |
| SD-026-D (incl. D-3) | DECIDED | Unchanged |
| Finance ownership | As stated in §4.3 / §7.1 | Unchanged |
| Enrollment ownership | As stated in §7.2 | Unchanged |
| Monetary Remainder Aggregation (GQ-IA-25; draft record) | OPEN — NOT GOVERNED; DRAFT | Unchanged; not reopened |
| Dependency map | — | Unchanged |
| Decision register / ADR index | — | Unchanged |
| PO DIRECTION (§5) | — | Documented, NOT FORMALLY RATIFIED |
| Technical Design | NOT AUTHORIZED | NOT AUTHORIZED |
| Implementation | NOT AUTHORIZED | NOT AUTHORIZED |

SD-038, SD-039 and SD-040 do not become approved, confirmed or ratified as a result of this review. Their Business Truth status (CONFIRMED) and Formal Governance status (DEFERRED) are exactly as recorded in S1.

---

## 11. Explicit Exclusions

This document does NOT:
- ratify SD-038, SD-039 or SD-040;
- change SD-036 or SD-037;
- create a new governance decision ID;
- modify the dependency map or decision register;
- establish a technical data model, API, event, workflow or UI;
- authorize migrations or implementation;
- change Finance ledger rules;
- change PC-DEC-3;
- change Identity Anchor D;
- reopen Monetary Remainder Aggregation;
- modify any existing ADR.

It also does not:
- resolve the authority / provenance limitation recorded in §4.3 (how ADR-035's aggregate-structure position became superseded), or reopen or question the APPROVED Integration Contract Governance status recorded in §4.4;
- define when or how an allocation produces an Enrollment Financial Contribution;
- answer any question in §9.

---

## 12. Review Outcome and Next Governance Step

**12.1 Outcome.**
- The Project Owner business direction on unidentified family payments is documented (§5) and classified as `PROJECT OWNER BUSINESS DIRECTION — DOCUMENTED, NOT FORMALLY RATIFIED`.
- Family-Level Unallocated Credit, Payment Allocation and Monetary Remainder are distinguished (§6). Unallocated family credit is not a Monetary Remainder and is not an Enrollment Financial Contribution by default.
- Finance, Enrollment and Management boundaries are preserved (§7).
- Eight governance questions are preserved as OPEN (§9).
- All existing statuses are preserved (§10).

**12.2 Next governance step.** Any of the following would require a separate, explicit Project Owner authorization. None is started or implied by this review:
- a governance decision on SD-038, SD-039 and SD-040, and on whether the §5 direction is to be ratified;
- governance answers to the §9 questions;
- resolution of the authority / provenance limitation recorded in §4.3.

Technical Design Governance and Implementation remain NOT AUTHORIZED.

---

**Status: GOVERNANCE REVIEW — NOT A RATIFIED DECISION — AWAITING PROJECT OWNER REVIEW**
